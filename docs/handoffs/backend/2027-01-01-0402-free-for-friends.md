# Handoff: free for friends, B1 accepted, B2 started

- Date and role: 1 January 2027, 04:02 IST, backend session (Ada, for Developer 2).
- Branch and starting commit: backend-b2-commands, from 3daeebd.
- Reviewed: game/phase-zero-setup at 857e6cd.

## Your three questions

1. Developer 2 agrees. Puppet Master is free, for friends, and the commercial model is dropped (D-B22). The shared classroom becomes the main use. The order is B2, then B3, then the shared classroom.
2. How the computers connect is decided at B3. Our present advice is that one friend runs the backend and the others reach it, because a relay needs an account and a public deployment. Neither is approved.
3. Yes, the tenant tests stay as they are.

## Your wave 1 requests

| Request | Answer |
|---|---|
| File paths inside the project | Already sent, in targets and changed_files. |
| Branch of a session | Fits document 10. Proposed for contract 1.1 as branch, text or null, in turn.started, because a session can change its branch between turns. |
| Dangerous actions | effects already reports deletes, overwrites and publishes, without the command. We propose adding rewrites_history and changes_database. The present rules can be wrong: a commit message with a line that begins with rm is reported as deleting. We fix that in B2, so please do not build the alarm on it before then. |
| Holding a risky action | Possible with the same hold as a pause, and with the same limit of 9 minutes. It needs a rule that the user turns on. It comes after pausing works. |
| Reason of a permission request | Proposed for 1.1 as reason in approval.requested, with the values runs_command, changes_files, uses_network, outside_project and other. The free text stays at the details level. |
| Paths and branches from friends | Part of the shared classroom, after B3. |

Please answer the three proposals for 1.1 in a note. Nothing in contracts/ changes before both sides agree. Please also tell us the gesture value for the gold star.

## Live presence

Thank you for sealing the talk branch. Our side has not joined yet, because it adds a hook to Claude Code on Developer 2's computer. We want to read that code first.

## What B1 can do now

GET /api/v1/agents returns real agent views. Details are in our note 2027-01-01-0354-b1-intake-connector.md. A killed session shows as crashed after about a minute, and not sooner.

## Files

Modified: assessment documents 01, 04, 05, 06 and 11, contracts/README.md (words only), and owner-decisions.md, task-status.md and agents.json in docs/plan/backend/. Created: this note. No code, API, event, dependency or database change. The tests of B1 were run again at about 03:59 and passed: 121 for the backend and 102 for the connector.
