# Codex brief: robots act out what their session is really doing

Spike work only, in spikes/animation-preview/ (and reading spikes/presence/hook.py). Do not commit, do not use the network, do not touch node_modules.

## The problem

The owner's words: "its not just the animations, its even the use cases too, what theyre doing and how". Today a robot has one of a few states (working, waiting, stuck, idle), so every working robot types the same way whatever its session is doing. The office should show the real activity: which file it is editing, that it is running the tests, pushing a branch, searching the code, reading the web, starting a helper, waiting for permission.

## Data that exists

Each agent from /api/agents has doing (one short phrase) and recent (up to five earlier phrases, newest first). The phrases come from spikes/presence/hook.py activity() and have fixed forms: "editing <path>", "reading <path>", "running <program> <action>" (for example "running npm test", "running git push"), "running a command", "searching the code", "reading the web", "starting a helper", "using <tool>", "fixing a failed step (<phrase>)", "reading a new message", "done with the turn", "waiting for an answer", "just starting".

For local sessions those phrases exist only if the presence hook is installed, which it is not yet. Add a fallback in serve.py local_agents(): when presence() returns nothing, read the last tool_use blocks from the session transcript (the same file last_words() reads) and turn the newest one into a phrase with hook.activity() imported from spikes/presence/hook.py, so the wording and the allowlist are identical. Fill doing (only when the session is busy) and recent (up to five distinct earlier phrases). Mark these agents with "activitySource": "transcript". Never publish them: in push_talk keep doing and recent out of the roster for agents whose activitySource is transcript. Never put any other transcript text anywhere.

For remote agents without a live roster, doing is empty; derive nothing beyond the latest commit subject, which is already shown.

## What to build

1. An activity parser in main.js that maps a phrase to a kind and a target: edit (path), read (path), test, build, install, git (action), command, search, web, helper, tool (name), fixing, message, done, waiting, starting, unknown.
2. A distinct desk action for each kind, built on the existing clips and robot.js controls (add new clips in clips.js where needed, same style and quality as animation v2, calm, no dancing):
   edit: burst typing, leans in. read: leaned back a little, hand on mouse, slow scroll gestures. search: hand on chin, short fast typing, looks across the screen. test or build: types once, leans back and watches, arms crossed; when the next phrase is fixing a failed step, switch to the stuck clip; when a test finishes without a failure, one small nod. git push or commit: types, then a small satisfied push of the hand toward the screen. web: reads with head forward. helper: turns the chair toward the empty neighbouring desk and gestures, as if handing work over. waiting: the existing wait clip plus a raised hand when the player is close. message: turns toward the player. done: stretches once, then idle. unknown: idle with the screen showing No signal.
3. The monitor shows the activity for real: a header line with the actual phrase (for example "editing spikes/animation-preview/main.js" or "running npm test") and a body that fits the kind: code lines for edit and read, a terminal with progress dots for test, build and git, a search box for search, a browser frame for web. The body is plainly decorative; only the header is information, so it must be the real phrase, truncated with an ellipsis if long. Redraw only when the phrase changes.
4. A short live timeline on the report card's first page: "Now: <doing>" then the recent phrases, labelled "Earlier". Nothing invented; empty lists say "No activity reported yet."
5. Answers. When the player asks a robot what it is doing, the answer uses doing and recent in plain sentences, for example "Right now I'm editing main.js. Before that I ran the tests and read world.js." If there is nothing, keep today's answer.

## Rules

Every visible word comes from the agent list or is plainly labelled; use textContent only. Voices stay off. Keep all existing behaviour (stand-up, report cards, directory, hits, talk relay, gaze, recoil). Check every .js with node --check and serve.py with python3 -m py_compile. Write a short report: what changed, and any phrase forms you could not map.
