# Handoff: the preview shows the real sessions instead of sample robots

- Date and role: 1 January 2027, game session manager (Developer 1).
- Branch: game/phase-zero-setup. This is a spike in spikes/animation-preview and is not product code.

## What changed

At the owner's request, the eight imaginary robots are gone. Each robot is now a real session, and desks with no session stay empty. spikes/animation-preview/serve.py answers /api/agents on 127.0.0.1 only. It lists the Claude Code sessions on this computer that work in this repository, taken from `claude agents --json`, and live. It also lists Developer 2's backend manager and workers, inferred from commits on origin/backend and from the handoff notes of the last six hours. Those are labelled "seen through GitHub", and their state can be minutes old. The page asks again every five seconds.

When asked what it is doing, a robot answers with its state and its real last commit. Instructions typed or spoken to a robot are still saved only in this browser and are not sent to the real session, and the page says so. Sending them is the connector's job (document 06).

## Checked

In WebKit at 1440 by 900 and 390 by 844, the page has six robots (game manager, simulator, backend manager, workers A, B and C), no page errors and no sideways scrolling. "Simulator, come here", questions, an instruction to Worker B and "everyone, go back to your desk" all behave as described.

## Limits

A worker's state is a guess from how recent its commits are. A session on Developer 2's computer that has not committed is invisible. Status words from `claude agents` other than busy and idle are mapped to waiting, failed or unknown without having been seen.

## Files

Changed in spikes/animation-preview: serve.py, main.js, world.js, index.html. Created: this note.

## Addition: talking to the game manager

The owner will talk to the game manager through the preview. What is typed or spoken to the Game manager robot is now passed on, except movement words such as "come here". serve.py appends it to inbox.jsonl in the system's temporary folder, outside the repository, and accepts it only from the page itself. The game manager session watches that file and appends its answers to replies.jsonl, which the page reads every 2.5 seconds and shows as the robot's line. A WebKit run checked the whole loop. The other robots still only save what they are told, because reaching their sessions is the connector's job.
