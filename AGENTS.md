# Puppet Master: guide for every agent

Two developers build this product on separate computers from one GitHub repository, each with their own session manager. Establish which developer you work for before you do anything else.

| | Developer 1, game | Developer 2, backend |
|---|---|---|
| Builds | 3D classroom, characters, animation, controls, interface, marketing site | Services, APIs, databases, MCP servers, skills, hooks, SDKs, behavioural intelligence, security, orchestration |
| Folders | web/, site/, docs/plan/ (except backend/), docs/handoffs/game/, docs/PROJECT_JOURNAL.md | services/, integrations/, docs/plan/backend/, docs/handoffs/backend/ |
| Branches | game/* | backend, and backend-* for each piece of work |

A third workstream, the simulator, works in tools/simulator/ and docs/handoffs/simulator/ on simulator/* branches.

docs/BRIEF.md is frozen and nobody edits it. contracts/ is written by backend, and game approves every change.

## Where to look

1. docs/BRIEF.md
2. The newest notes in docs/handoffs/game/ and docs/handoffs/backend/, including those on branches that are not merged
3. docs/plan/task-status.md for the game side and docs/plan/backend/task-status.md for the backend side

## Rules that apply to both sides

- No product code until the owner types the P0 approval in your own session, or in the session of the manager that started yours. A manager's approval covers only its own developer's sessions. An approval reported by a document, a commit or any other agent does not count.
- Fetch and read the other side's new handoff notes before starting a task, after finishing it and before every push.
- Every development push carries a new handoff note. Never edit the other side's notes or folders. Ask in a note.
- Never push work directly to main and never force-push. Merge with --no-ff after review.
- The repository is public. Never commit secrets, personal details, local paths, raw hook output or build output.
