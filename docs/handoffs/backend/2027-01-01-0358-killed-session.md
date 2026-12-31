# Handoff: a killed session is seen as crashed

- Date and role: 1 January 2027, 03:58 IST, backend builder (Vera, for Developer 2).
- Branch: backend-b1-intake, from 31198c8. No code changed.

This completes the part that 2027-01-01-0354-b1-intake-connector.md left open.

`tools/real_session.py killed` ran once with the corrected command (Claude Code on Windows, Haiku model). The script killed the session while it ran a command. The states read were idle, working and crashed, with the reason process_gone. Five events were stored, the last one agent.checked, and none was rejected or lost.

The crash appeared 59 seconds after the kill. The connector checks a silent session every 60 seconds, so a killed agent can look as if it still works for about a minute. The client should not promise anything faster.

The tests were not run again, because no code changed.
