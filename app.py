import asyncio
import json
import os
import sys
from contextlib import asynccontextmanager
from pathlib import Path
from typing import TypedDict

import psycopg
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from langgraph.graph import StateGraph, START, END
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from pydantic import BaseModel, Field
from sklearn.feature_extraction.text import TfidfVectorizer

from guard import route, redact, UNKNOWN

encoder = TfidfVectorizer(stop_words="english")


def vector(q):
    return json.dumps(encoder.transform([q]).toarray()[0].tolist())


@asynccontextmanager
async def lifespan(app):
    docs = {}
    for path in sorted(Path("policies").glob("*.md")):
        for section in path.read_text(encoding="utf8").split("## ")[1:]:
            title, body = section.strip().split("\n", 1)
            docs[path.name + " / " + title] = body
    encoder.fit([k + " " + v for k, v in docs.items()])
    with psycopg.connect() as db:
        db.execute("DELETE FROM policies")
        for source, body in docs.items():
            db.execute("INSERT INTO policies VALUES (%s,%s,%s::vector)",
                       (source, body, vector(source + " " + source + " " + body)))
    yield


class State(TypedDict, total=False):
    action: str
    value: str
    answer: str
    source: str


def policy(s: State):
    q = s["value"]
    with psycopg.connect() as db:
        row = db.execute("""SELECT source, body, embedding <=> %s::vector AS distance
                            FROM policies ORDER BY distance LIMIT 1""", (vector(q),)).fetchone()
    if not row or not row[2] < 0.82:
        return {"answer": UNKNOWN}
    return {"answer": row[1], "source": row[0]}


async def balance(s: State):
    params = StdioServerParameters(command=sys.executable, args=["employee.py"],
                                   env={k: v for k, v in os.environ.items() if k.startswith("PG")})
    async with asyncio.timeout(15), stdio_client(params) as streams:
        async with ClientSession(*streams) as client:
            await client.initialize()
            result = await client.call_tool("leave_balance", {"employee_id": s["value"]})
            if result.isError:
                raise ValueError("Lookup failed")
            days = int(result.content[0].text)
            return {"answer": f"You have {days} leave days left.", "source": "PostgreSQL / MCP leave_balance"}


def create_ticket(s: State):
    with psycopg.connect() as db:
        key = db.execute("INSERT INTO tickets(category) VALUES (%s) RETURNING id", (s["value"],)).fetchone()[0]
    return {"answer": f"Created mock {s['value'].upper()} ticket #{key}.", "source": "Demo service desk"}


graph = StateGraph(State)
graph.add_node("stop", lambda s: {"answer": s["value"]})
graph.add_node("balance", balance)
graph.add_node("policy", policy)
graph.add_node("ticket", create_ticket)
graph.add_conditional_edges(START, lambda s: s["action"], ["stop", "balance", "policy", "ticket"])
for name in ("stop", "balance", "policy", "ticket"):
    graph.add_edge(name, END)
agent = graph.compile()
app = FastAPI(lifespan=lifespan)


class Question(BaseModel):
    question: str = Field(min_length=1, max_length=500)


@app.post("/ask")
async def ask(request: Question):
    action, value = route(request.question)
    try:
        result = await agent.ainvoke({"action": action, "value": value})
        return {"answer": redact(result["answer"]), "source": redact(result.get("source", ""))}
    except Exception as exc:
        print("Helpdesk failure", action, type(exc).__name__, flush=True)
        return {"answer": "Service unavailable. Please try again.", "source": ""}


app.mount("/", StaticFiles(directory="dist", html=True))
