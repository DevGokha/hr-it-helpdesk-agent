import psycopg
from mcp.server.fastmcp import FastMCP

server = FastMCP("Employee records")


@server.tool()
def leave_balance(employee_id: str) -> str:
    """Return remaining leave days for the demo employee only."""
    if employee_id != "E102":
        raise ValueError("Access denied")
    with psycopg.connect() as db:
        db.execute("SET TRANSACTION READ ONLY")
        row = db.execute("SELECT days FROM employees WHERE id=%s", (employee_id,)).fetchone()
        if not row:
            raise ValueError("No balance available")
        return str(row[0])


if __name__ == "__main__":
    server.run(transport="stdio")
