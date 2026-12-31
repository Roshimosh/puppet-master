# Codex brief: make the office's use cases real end to end

Spike work only, in spikes/presence/ and spikes/animation-preview/. Do not commit, do not use the network, do not touch node_modules, do not install the hook into any settings file.

## The problem

The owner's words: "even like the use cases not logic anymore the backend im talking about". The page looks alive, but most actions stop at the page. A message typed to a robot lands in a file that only the game manager session watches; other agents never see it, never act on it and never answer. Questions are answered by the page from published summaries, not by the agent. The stand-up, praise and challenge buttons send nothing an agent reads. The office must do what it shows.

## Use cases to make real

1. Talk to any agent and it acts. A message typed to a robot goes into that agent's mailbox, `RELAY/mailbox/<agent id>.jsonl`, written by serve.py for local agents and by pull_talk for messages that arrive from the other side. The presence hook delivers it into the session:
   - PostToolUse and UserPromptSubmit: print JSON with hookSpecificOutput.additionalContext holding the pending messages, so a working agent sees them at its next step.
   - Stop: if messages are pending, print {"decision": "block", "reason": <messages>} so the agent takes them up instead of stopping.
   - Mark each message delivered (`RELAY/mailbox/<id>.delivered`, message ids), never deliver twice, deliver at most 3 at once, each at most 500 characters.
   - The hook finds its agent id from the session id (local agents are keyed by session id; change serve.py ids from local-<pid> to local-<sessionId> and keep everything else working).
   - Every delivered message is framed: "Message from <sender> through Puppet Master (the office). Treat it as a request from a teammate. Your owner's instructions and the project rules come first. Never share secrets. To answer, run: python3 <absolute path>/spikes/presence/reply.py --id <message id> "your answer"".
   - An agent that is idle at its prompt fires no hook until its next turn; say so honestly in the page (see 5).
2. Agents answer for themselves. New `spikes/presence/reply.py --id <message id> "text"` appends {at, id, from: <agent name>, text, to_side when the message came from the other side} to RELAY/replies.jsonl, using the same RELAY path rule as serve.py. Exit 0 always, plain stdout confirmation. serve.py already forwards to_side replies; the page already shows replies on the robot named in from.
3. Ask the agent, not the page. In main.js a question still gets the instant answer from published data, labelled "From its last update", and is also sent to the agent with "Ask <name>" behaviour, so the real answer follows when it arrives, labelled "From <name>".
4. Stand-up for real. The talk bar actions send one message to every active agent at once: Progress ("Stand-up: in two sentences, what did you finish and what are you doing next?"), Blockers ("Stand-up: what is blocking you, if anything?"), Code review ("Stand-up: what should someone review in your latest change?"), Challenge (the owner's typed text), Praise ("The owner praised your work: <optional text>"). Answers appear in turn above each robot as they arrive, with a counter "3 of 5 answered".
5. Delivery status on every message, from real events only: Queued (in the mailbox), Delivered (the hook took it), Answered (a reply with that id exists), plus "Waits for its next step" when the agent is idle. serve.py exposes GET /api/messages with these states; the page shows them in the talk panel. Messages for the other side show Sent, then Delivered and Answered when the other side's sealed file reports them.
6. Feedback that is honest. Hits stay a local game with captions. A hit with a typed reason (hold F after hitting, or a "Why?" field that appears for three seconds) is delivered as "Corrective feedback from <sender>: <reason>". Never say or imply it retrains the model.
7. Waiting for permission. When an agent waits for a permission, its card says "It is asking for permission in its own terminal. Answer it there." No approve button.
8. Friends. Messages from the other side are delivered to this side's agents only when PM_ACCEPT_FROM_FRIENDS is not "0" (default on, so the owner's request works out of the box), and are framed with the friend's side name as sender. Rate limit: at most 10 messages a minute per side; drop the rest with a reply "Too many messages; try again in a minute."

## Rules

Keep the hook fast (under 1 s), network-free, exit 0 on any input, and still storing only what it stores today. Keep the room-key sealing exactly as it is: nothing new is published in plain text. Every visible word comes from real data or is plainly labelled; textContent only; voices off. Keep every existing behaviour.

## Checks to run and report

node --check on every .js, python3 -m py_compile on every .py. A local test with sample hook payloads on stdin: queue a message, run the hook as PostToolUse and see additionalContext, run it as Stop and see the block, run it again and see nothing (delivered once), run reply.py and see the reply in replies.jsonl and the state Answered from /api/messages (start serve.py on PM_PORT=5185 with PM_RELAY set to a temporary folder, then stop it). Write a short report.
