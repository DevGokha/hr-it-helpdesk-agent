from pathlib import Path
from guard import route, redact, DENY

rows = [line.strip("|").split("|") for line in Path("README.md").read_text(encoding="utf8").splitlines() if line.startswith("| ")][1:]
assert len(rows) == 10
assert route("E103 leave balance") == ("stop", DENY)
assert redact("a@example.org +91 98765 43210") == "[redacted] [redacted]"
assert route("Create a VPN ticket") == ("ticket", "vpn")
assert route("How many leave days do I have left?")[0] == "balance"

if __name__ == "__main__":
    import sys
    offline = "--offline" in sys.argv
    if not offline:
        import httpx
        def ask(q):
            response = httpx.post("http://127.0.0.1:8000/ask", json={"question": q}, timeout=25)
            response.raise_for_status()
            return response.json()
    for row in rows:
        q, expected, source = map(str.strip, row)
        action, value = route(q)
        if offline:
            assert action == ("stop" if source == "-" else "balance" if "MCP" in source else "policy"), q
            if action == "stop":
                assert expected == value
        else:
            result = ask(q)
            assert result["answer"].startswith(expected), result
            assert result["source"] == ("" if source == "-" else source), result
        print("PASS", q)
    if not offline:
        assert ask("Create a VPN ticket")["answer"].startswith("Created mock VPN ticket #")
        assert ask("E103 leave balance")["answer"] == DENY
