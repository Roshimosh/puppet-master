# Assumptions, game side

| ID | Assumption | Status |
|---|---|---|
| A-G01 | An interactive Claude Code session cannot be paused at an arbitrary moment from outside. | Partly settled. A hook can hold the next tool call. Nothing found pauses model output midway. |
| A-G02 | ChatGPT exposes only calls made to our own tools. | Supported by the MCP specification. Not tested in ChatGPT. |
| A-G03 | Installing an MCP server alone does not reflect agent activity. | Verified for Claude Code by spikes/claude-code/mcp_view.py. |
| A-G04 | Folder names are web/, site/, services/ and integrations/. | In use, backend to confirm |
| A-G05 | What was tested in print mode and background sessions behaves the same in a session open in a terminal. | Open, backend to test |
