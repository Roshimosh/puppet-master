# Handoff: integration decisions

- Date and role: 1 January 2027, 02:49 IST, backend session (Developer 2).
- Branch and starting commit: backend, from 7e9f110.
- Reviewed: game/phase-zero-setup at 3783a4e, simulator/s0-planning at 976dce4 and main at 488c272.

## Decided by Developer 2

1. When a hold reaches its time limit, the waiting call is refused. If Puppet Master itself fails, the agent carries on.
2. Waking an idle session is off by default, and the user switches it on.
3. The installer may add telemetry settings with the user's consent, and never replaces existing ones.
4. The hook token may be stored as plain text with limited rights, only if Claude Code's store for plugins cannot hold it.
5. Sessions started by Puppet Master itself wait for the second release.

The P0 approval has not been given.

## What this means for the web client

These are requirements. How to meet them is Developer 1's decision.

- A message or homework for an idle agent can wait for a long time, or expire, if the user has not switched on waking.
- Cancel takes effect at the agent's next tool call, not at once.
- Token use can be missing. Missing must not be shown as zero.

## Files

Created: this note. Modified: docs/plan/backend/owner-decisions.md. There is no code, API, event, dependency or database change, and nothing to test.

## Upcoming changes

Documents 05, 06, 07 and 01, then the roadmap in 11. The questions in our note of 02:40 are still open.
