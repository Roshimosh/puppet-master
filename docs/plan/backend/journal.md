# Backend journal

The game side owns docs/PROJECT_JOURNAL.md, so the backend side keeps its own record here.

## 2027-01-01: a brief that was not the brief

The backend manager's instructions had a placeholder where the path to the brief should have been, and no brief was on Developer 2's computer. Developer 2 asked for a draft, and one was written, with its proposals marked.

When Developer 2 named the GitHub repository, it turned out that Developer 1's side had already published the real brief, planning files, integration research, spikes and a competitors document. The backend draft was withdrawn and the real brief adopted unchanged. The two sides had also started from unrelated histories, so the backend work was moved onto the shared first commit before anything was pushed. The planning files with clashing names moved to docs/plan/backend/, as the game side had proposed.

The workers were already writing from the withdrawn draft. They were told what had changed and pointed to the game side's evidence, so that the same tests are not run twice.

## 2027-01-01: sessions that would not start

Developer 2 asked for several sessions at once. The desktop app did not start them, because the repository had not been opened by the user, and the computer had about 0.2 GB of memory free. The manager first reported them as running without checking, and corrected that. The work now runs as background workers inside the manager's session.

## 2027-01-01: the backend role and phase B0

Developer 2 made this session the backend architect and engineer and set phases B0 to B6, starting with B0 only. B0 matches the backend half of phase zero, so the work already running was kept.

The inspection found a third workstream, a simulator, which had published a provisional contract while the backend was writing its own. The worker on documents 05 and 06 was told to start from that contract and answer each part, so that only one results.

Worker D's documents needed one correction round. The manager had doubted a quotation from Anthropic's usage policy because a search did not find it. The worker showed the exact sentence, and a second check confirmed it. The mistake was in the manager's search.

The simulator then aligned its contract with seven state names it found in the backend's work brief. Those names came from the withdrawn draft and should have been removed when the real brief was adopted. They were withdrawn, and the simulator was told before anything was built on them. The lesson is to delete withdrawn text and not only add a warning above it.

## 2027-01-01: architecture, data, security and cost accepted

Worker C's four documents passed their checks. The manager confirmed the memory figures for Neo4j and Docker, the hook limits, the directory rules and the model prices at their sources, and recalculated the cost table.

The most important result came from a small test. Patterns that search for secrets missed 2 of 20 made-up ones, so the design collects only a short list of fields and discards everything else, instead of relying on redaction.

## 2027-01-01: three design decisions

Developer 2 accepted the reduced technology list for the first release, the changed phase order and the narrow meaning of orchestration. The workers were told at once, because two documents still being written depend on them. The game side had asked for the wider technology list to be argued before anyone relied on it, and this settles that too.

## 2027-01-01: integrations accepted

Worker A ran real Claude Code sessions on Windows. A tool call was held for 90 seconds and then ran, an idle session was woken from outside, and the agent worked normally without our program. One check failed: a stopped background session was still listed as done about two seconds later.

The work also corrected the manager's accepted documents. The hook token had been described as able only to send events, which is impossible because the answers to hooks carry messages. Documents 04 and 10 were changed. The manager checked the claims about hooks, telemetry and plugin secrets in the official documentation, and read the saved evidence for private details.

## 2027-01-01: development starts

Developer 2 approved P0, and steps 1 and 2 of B1 were built with tests written first. The backend starts its own PostgreSQL, signs the browser in with a link that works once, and gives connectors a token that is stored only as a hash. Tenants are kept apart by the database itself. The tests were run once without row security and failed, which shows that they notice when it is missing.

Running the whole program found a fault that the tests had not: its database kept running after the backend stopped, because uvicorn repeats the stop signal and ended the program before the clean-up. A test now starts and stops the whole program.

Worker B's documents passed their checks. One empty merge commit was pushed to main by mistake, because the game side had already merged the same work. The merge script now skips a merge that brings nothing new.
