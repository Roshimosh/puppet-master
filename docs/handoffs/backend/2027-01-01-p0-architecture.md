# Handoff: architecture, data model, security and cost

- Date and time, with time zone: 2027-01-01, 02:39 IST
- Developer role: Developer 2, phase zero worker C
- Branch and starting commit: backend-phase-zero, from fb3b900. The worker made no commit. The manager commits these files.
- Version tag, if one was made: none

## Completed work

Drafts of four assessment documents: 04 system architecture, 09 database schema and retention, 10 security and privacy requirements, and 12 infrastructure and cost.

## Files created, modified or removed

Created docs/assessment/04-architecture.md, 09-data-model.md, 10-security-and-privacy.md, 12-infrastructure-and-cost.md and this note.

## Architectural decisions, and why

These are proposals until Developer 2 approves them.

- The first release has three parts on one computer: a connector, a backend and PostgreSQL. The connector is separate because agents wait for its answer while the backend may be restarting.
- Neo4j, Docker, LangGraph, scikit-learn, Amplify and Redis are recommended for later. gRPC is a close call, also recommended for later. FastAPI is recommended as an addition. Nothing has been removed from Developer 2's list.
- Content is not collected. The connector keeps a short list of fields and discards the rest, because pattern matching alone missed made-up secrets in a small test.
- The language model that reviews work has no tools and cannot set severity, block or send anything.
- Feedback carried into later sessions is a separate, switchable feature that is off by default, because Anthropic's directory policy appears to forbid it for listed software.

## API, event and schema changes

None in contracts/. Document 09 follows the envelope and types in the draft of document 05 as read on 2027-01-01. Document 10 is stricter than that draft at the basic consent level: the session title, the name of a receiving agent and the file name of anything outside the project must be empty, and the summary line is built from fixed words and project paths.

## Dependencies introduced or modified

None installed. The first release would need Python 3.12 or later, FastAPI and PostgreSQL.

## Tests performed and their real results

- Redaction patterns were tried in Node on made-up strings. 18 of 20 secrets were removed, and 6 of 8 harmless strings were left unchanged. A second pass changed 1 of the 20. A hostile 1 MB input ran for more than 50 seconds, and at 2,000 characters the slowest of eight took 9 milliseconds.
- A refused connection to an unused local port took 0 to 25 milliseconds in six tries. A first web request to it took 97 milliseconds, including start-up.
- The computer had 7.4 GB of memory, with 0.7 to 0.9 GB free.
- Cost figures were calculated by a script from the stated assumptions.

The test scripts were temporary and are not in the repository. No database, Docker or product code was run. The memory use of the proposed parts was not measured.

## Known issues and pending work

- Documents 01, 02, 03, 06 and 07 were not available when these were written. Each document ends with what it assumes about them.
- Amazon publishes two price lists for Amplify. The one a new account receives is unknown.
- The reading of Anthropic's directory policy is ours and has not been confirmed by Anthropic or a lawyer.

## Expected impact on the other developer

- The backend decides state. The web client only displays it.
- The local backend serves the web client as static files.
- Event text must be shown as plain text.
- Appearance is stored as JSON in a format Developer 1 owns.
- Commands can be delivered without being obeyed, and the interface must keep the two apart.

## Actions required from the other session manager

1. Say whether D3.js will be used for charts in the panels.
2. Check that the web client can be built as static files.
3. Define the appearance format, and measure the classroom's memory use for document 08.
4. Agree to a departure from the brief: a local release has no account to create, so onboarding starts with installation.

## Upcoming work that may affect shared components

Requests to the backend manager: record the onboarding departure, update the earlier assumption that PostgreSQL always needs a host other than Amplify, and carry the platform policy risk in document 14. Contracts need the consent level, the synthetic mark on a connector and the stricter field rules above.
