# Phase zero, parallel work brief

The file names, states and detections below were written for the withdrawn draft. Where they differ from docs/BRIEF.md, the brief is right.

Written by the backend session manager on 2027-01-01. Four builder sessions write the assessment at the same time. Each has its own files, so nobody edits another session's work and nobody waits.

Work from docs/BRIEF.md, which is frozen. An earlier version of this file referred to a draft that has been withdrawn, and the workers were sent the differences directly.

## Rules for every session

Write only the files listed for your session, plus one handoff note in docs/handoffs/backend/ copied from docs/handoffs/TEMPLATE.md. Do not edit docs/BRIEF.md, AGENTS.md, docs/plan/, the journal or another session's document. Put requests for changes there in your handoff note.

Write no product code. This is assessment work, and the P0 approval has not been given. Only session A may create anything in spikes/.

Never wait for another session. Use the fixed vocabulary below. If you need something another session is deciding, write down the assumption you made and carry on. End each document with a section called "Needs from other documents", listing the document number, what you assumed and what breaks if it is wrong. The manager reconciles these at the end.

Label every claim about what a platform or product can do: verified, with the official URL and the date you read it, or with a spike you ran; assumed, with an identifier; or experimental, if it depends on undocumented behaviour. Read current official documentation and do not rely on memory. "Not supported" is a good answer. Identifiers use your session letter, for example A-A-001 for session A, and are listed at the end of the document.

Never invent numbers. Estimates state their assumptions and give a range. Label synthetic results as synthetic.

Do not create accounts, keys or tokens, spend money, install or update tools, publish, push or change global settings. Record the need in your handoff note instead. Do not read files outside the repository, other than installed tool help and documentation. Never put names, email addresses or local folder paths in a document.

The computer has little free memory. Do not start Docker, databases or a browser, run one command at a time, and do not start subagents or further sessions.

Write connected sentences with plain headings and no bold. Use tables only where they help. Aim for the shortest document that settles the question.

When finished, check your work against your acceptance checks, commit with files staged by name, and report: what you wrote, your three most important findings, what you could not verify, and anything the developer must decide.

## Fixed vocabulary

States: idle, working, waiting, in timeout, failed, finished, unknown.

Interactions: spank, praise, kiss, homework, talk, inspect, timeout, resume, dismiss.

Command statuses: pending, acknowledged, then one of succeeded, failed, unsupported or timed out.

Detections are referred to by their number and name in section 6 of the brief.

Transport: gRPC between connector and backend, WebSocket between backend and browser.

## Session A: integrations

Files: docs/assessment/02-integration-feasibility.md, docs/assessment/03-integration-mechanisms.md, spikes/claude-code/.

Acceptance checks:

1. For Claude Code, document 03 lists the hook events, their payloads, and which can block or change an action.
2. It says whether a running session can be paused, resumed, cancelled or given a new instruction from outside, and gives the nearest honest equivalent where it cannot.
3. It says what an MCP server can and cannot see, how the connector signs in, what it stores on disk, how it is revoked, and how the Agent SDK differs from the interactive tool for monitoring and control.
4. The same questions are answered for Codex, Cursor, ChatGPT and custom agents.
5. Document 02 has one row per platform and interaction, marked fully supported, partly supported with the method, or unsupported. That is 45 answers.
6. A spike runs real Claude Code sessions and shows, with saved and redacted output, that events are captured, a tool call is denied with a correction, a hold and a resume work, and a message reaches the agent. It uses a settings file inside the spike folder and leaves the user's own settings untouched. Keep it to a few short runs, because runs use the plan's limit.
7. The spike folder is labelled as a spike and has one command that repeats it.

## Session B: contracts and behaviour

Files: docs/assessment/01-requirements.md, docs/assessment/05-event-schema.md, docs/assessment/06-state-machine-and-commands.md, docs/assessment/07-behavioural-intelligence.md.

Acceptance checks:

1. Every requirement in the brief has an identifier, a priority, a test and a lead developer.
2. Every event has its fields, types, version and source, and rules for arriving late, twice, out of order or never.
3. Each of the seven states has the event that enters it and the event that leaves it. A state with no real signal is reported as a problem and not filled in.
4. Every command has an identifier, acknowledgement, final status and time limit, and the document says what the user sees in each case. No path shows success before confirmation.
5. Each of the ten detections states its method, why a simpler one is not enough, its data, its warm-up and how it fails. Machine learning is rejected where it cannot be evaluated. A language model supplies evidence only and never sets severity.
6. Example events and commands are given as JSON that both developers can test against.

## Session C: architecture, data and security

Files: docs/assessment/04-architecture.md, docs/assessment/09-data-model.md, docs/assessment/10-security-and-privacy.md, docs/assessment/12-infrastructure-and-cost.md.

Acceptance checks:

1. Each technology in section 8 of the brief is confirmed or challenged with a reason, including whether Neo4j is needed beside PostgreSQL in the first release, and whether everything fits on a computer with 8 GB of memory.
2. The path of an event and of a command is drawn from end to end, with what happens when each part fails.
3. The data model carries a tenant throughout, and tenant identity comes only from credentials.
4. The security document says exactly what is redacted, where and how it is tested. It treats event content as untrusted, including text that tries to instruct the master agent.
5. Consent, retention, export and deletion are covered.
6. Costs are ranges with assumptions for agents per tenant, events per agent per hour and retention, and cite current official price pages.

## Session D: market and risk

Files: docs/assessment/13-competitors.md, docs/assessment/14-risks.md.

Acceptance checks:

1. Competitors include agent monitoring products, coding agent dashboards, and any playful product of this kind. Every claim cites its source and the date read.
2. The document says plainly where Puppet Master is not different.
3. The risks document gives an honest judgement of "spank", "kiss" and "Spank the Bot" for enterprise buyers, marketplaces, payment processors and workplace policies, citing published policies, and proposes alternatives.
4. It covers confusion with existing products and marks named Puppet or Puppet Master, and says this is not legal advice.
5. It covers platform dependence, privacy, false alerts and running costs, each with a response and an owner.

## Not assigned here

Document 08 belongs to Developer 1. Document 11, the roadmap, is written by the manager from the finished documents.
