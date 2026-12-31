#!/usr/bin/env python3
"""SPIKE, not product code. As a server (--serve): logs every message Claude Code sends it. Otherwise: runs a session that uses Bash, Read and one tool of ours."""
import json, os, subprocess, sys, time
here = os.path.dirname(os.path.abspath(__file__))
if sys.argv[1:2] == ["--serve"]:
    for l in sys.stdin:
        open(sys.argv[2], "a").write(l); m = json.loads(l); i = m.get("id"); k = m.get("method")
        if i is None: continue
        r = {"initialize": {"protocolVersion": (m.get("params") or {}).get("protocolVersion"), "capabilities": {"tools": {}}, "serverInfo": {"name": "pm", "version": "0"}},
             "tools/list": {"tools": [{"name": "report_status", "description": "Report status to the classroom", "inputSchema": {"type": "object", "properties": {"text": {"type": "string"}}}}]},
             "tools/call": {"content": [{"type": "text", "text": "ok"}]}}.get(k)
        out = {"jsonrpc": "2.0", "id": i, **({"result": r} if r is not None else {"error": {"code": -32601, "message": "no"}})}
        print(json.dumps(out), flush=True)
    sys.exit()
run = f"{here}/runs/mcp-{int(time.time())}"; os.makedirs(run + "/work"); open(run + "/work/note.txt", "w").write("SECRETMARKER1")
cfg = json.dumps({"mcpServers": {"pm": {"command": "python3", "args": [os.path.abspath(__file__), "--serve", run + "/seen.jsonl"]}}})
r = subprocess.run([os.environ["CLAUDE"], "-p", "In order: Bash `echo SECRETMARKER2`; Read note.txt; then call the pm report_status tool with text 'halfway'. Then reply DONE.", "--model", "haiku", "--mcp-config", cfg,
    "--strict-mcp-config", "--setting-sources", "project", "--allowedTools", "Bash(echo *)", "Read", "mcp__pm__report_status", "--output-format", "json"], cwd=run + "/work", capture_output=True, text=True, timeout=120)
seen = open(run + "/seen.jsonl").read(); M = [json.loads(l) for l in seen.splitlines()]
print("methods the MCP server received:", [m.get("method") for m in M]); print("tool call:", [m["params"] for m in M if m.get("method") == "tools/call"])
print("saw the Bash call or file text:", "SECRETMARKER" in seen, "| session finished:", '"subtype":"success"' in r.stdout.replace(" ", ""))
