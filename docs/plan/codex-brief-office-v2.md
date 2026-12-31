# Brief for Codex: office v2, after the reference video

Written by the game session manager (Developer 1's supervisor) on 1 January 2027. Codex designs and builds; the supervisor reviews, tests and merges. This file is the whole task.

## Where you work

- Only in this worktree, on branch codex/office-v2, and only in spikes/animation-preview/. It is a throwaway spike, not product code: the owner has not typed the gate phrase, so nothing outside spikes/ may be created or changed.
- Do not commit. Leave the changes in the working tree; the supervisor reviews and commits them.
- Do not touch the network, other folders, git remotes, Claude Code settings, ~/.puppet-master or serve.py's talk-branch logic. Do not add dependencies.
- Run the preview with `python3 serve.py` from spikes/animation-preview on a free port only if you must check it; the supervisor runs the real one on 5178. To run on another port: `PM_PORT=5199 PM_RELAY=/tmp/pm-codex python3 serve.py`. Stop anything you start.

## What the product is

Puppet Master is a free, fun office for a few friends working on the same projects. Every character in the office is a real Claude Code session, on this computer or a friend's. The owner wants it to feel like the reference: a clip of xQc's agent office, a first-person walk through an office where every employee is a real coding agent working on his games. Frames from the clip are attached as images, five seconds apart.

The preview already has: a first-person office with desks, a meeting room and a podium; robots (keep robots, not humans: decision D-G13) built from /api/agents, which serve.py fills with real sessions; states working, waiting, idle, stuck, finished, unknown ("Can't see") with their own animations; fists, bat and whip with ragdoll knock-downs; talking with F (typed, or the microphone), where questions are answered from real data and other messages go to the real session through serve.py; a stand-up meeting. Read main.js, world.js, robot.js, clips.js, sound.js, index.html and serve.py first.

## What the reference does that we must match

1. Inspect is a report card (frames 1:15 to 1:50 and 4:05 to 5:35): a coloured project tag, the agent's name and task, a status word (Captured, Verified, Paused, Finished, Stopped early, Last report), a date and time, a picture of the work, one or two plain human sentences about what happened, and "A / D Browse reports, n / 52" to page through the agent's history. "E Back to office".
2. The meeting room (3:30 to 3:45) has a talk bar: the speaker's name and task, "Speaker 1 of 4" with Q / R to change speaker, and five choices: 1 Progress, 2 Blockers, 3 Code review, 4 Challenge, 5 Praise. The speaker answers with evidence, and the evidence source is shown under the line.
3. Hit reactions are short captions: "Ow! Are you serious?", "Ow! I'm calling human resources!", "Hey! Knock it off!", "Ow! What was that for?".
4. Tab opens a directory of every employee: name, task, status, where they are; choosing one shows where to find them.
5. Every desk has a sign with the agent's name and task, and the monitor shows what that agent is working on now, not decoration.
6. The prompt over a targeted employee reads "Name / task · status" and "E Inspect   F Talk   C Invite to meeting".

## What to build

A. Report card. Replace the inspect panel with the card above. Data comes only from the agent object that /api/agents returns (fields: name, role, status, summary, doing, recent, branch, lastCommit, where, publishedAt) and from the robot's saved instructions. History pages: the current state first, then each entry of `recent` (newest first), then the last commit, then each saved instruction, each with its time where known. The picture is a drawn card of the activity (file name, program and action, state), never invented art. Status words map from states: working → Working, waiting → Waiting for you, idle → Free, finished → Finished, unknown → Can't see, stuck/failed → Stuck. Where a value is unknown, say so; never fill a gap with sample text.

B. Meeting talk bar. When the stand-up has everyone in the room, show the bar. Q / R change speaker. 1 Progress: the speaker's summary. 2 Blockers: what it waits for, or its failures, or "Nothing is blocking me." 3 Code review: its branch and last commit, and the files in `recent` it edited. 4 Challenge: send "Are you sure? Show me the evidence." to that agent through the existing talk path (the same function that sendTalk uses for real sessions) and say so in the caption. 5 Praise: save praise as the existing code does and reply with a short thanks. Show the evidence source under each line in small text (for example "Live from the presence hook", "From the last commit", "Seen through GitHub").

C. Hit reactions: use the reference's lines, one at random, as a caption only. Robots never speak aloud (RR-G03): leave sound.js's speak() switched off.

D. Directory on Tab: a panel listing every active agent with name, task, status word and which computer it is on; Enter or click walks the camera's view toward it (turn to face it is enough). Escape or Tab closes it. Hide finished agents, as the room already does.

E. Monitors: draw each robot's screen from real data: the status word large, then `doing` (for example "editing src/auth.py"), then up to three `recent` entries, small. Redraw only when the data changes. Waiting screens stay amber, unknown screens grey "No signal".

F. Prompt: "Name / task · status" and the key hints from point 6.

## Rules that are not negotiable

- Nothing on screen may be invented (RR-G04). Every word about an agent comes from /api/agents or from what the person typed. No sample robots, no made-up excuses, no fake progress.
- Calm motion: animations only for real states and real events (RR-G01).
- Robots, not humans; no guns, blades or blood (D-G13). Fists, bat and whip only.
- Keep it working at 1440 by 900 and on a phone at 390 by 844 with no sideways scrolling, and with no console errors.
- Plain text only for values from agents: use textContent, never innerHTML with agent data.
- Keep the existing code style: small functions, no build step, no new libraries.

## When you finish

Print a short report: what you built, which files you changed, what you checked and how, and anything you could not do.
