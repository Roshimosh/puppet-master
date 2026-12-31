# Codex office v2 and animation v2 merged

Date: 2027-01-01. Session: game manager (Developer 1). Status: spike, not product code; the gate phrase has not been typed in this session.

## What landed

Codex built both briefs in their own worktrees and branches, codex/office-v2 and codex/animation-v2, and this session reviewed, tested and merged them with --no-ff into game/phase-zero-setup.

Office v2 (main.js, world.js, index.html) adds report cards you browse with A and D, a stand-up talk bar with five actions (progress, blockers, code review, challenge, praise), a Tab directory that points the camera at a desk, live desk monitors and signs, silent hit captions, and touch controls on phones. Every card line comes from the live agent list; where a value is missing the card says so ("Time unknown", "Summary unknown"). One reviewer change: the blockers answer says "No blockers reported." rather than claiming nothing is blocking.

Animation v2 (clips.js, robot.js) adds individually varied idles with burst typing and mouse reaches, a single nod and fist pump in place of the dance, distance-driven walking with planted feet, directional recoil and staged get-ups, gaze tracking and state faces. Lighting was not changed.

## Checks

WebKit at 1440x900 and 390x844: no page or console errors, no horizontal overflow, 61 fps at the desks, all nine clips play. Checked again on the live server after the merge.

## Open

The animation hooks are not yet wired in main.js: speaker gaze (r.lookTarget), impact direction into dazed, removing the old sitting hop, typing sounds from r.sample.key. That is the next Codex brief. Sounds stay synthetic: the Epidemic Sound library reachable through Higgsfield is licensed per video, not for a game in a public repository, so it was not used.

## Later the same day

The animation hooks are wired (codex/anim-hooks, merged): robots look at the speaker, recoil away from the blow by fists, bat or whip, and the typing sound follows the key presses. Checked in WebKit with no errors at 61 fps.

The owner then asked for the robots to show what their sessions are really doing, not only nicer motion. docs/plan/codex-brief-activity.md briefs Codex on it: a distinct desk action and a real monitor header for each activity (editing a file, running the tests, pushing, searching, reading the web, starting a helper, waiting), a live timeline on the report card, and a local-only fallback that reads tool names from transcripts when the presence hook is not installed, never published.

## Real activity merged

codex/activity is merged. Each robot now acts out its session's real activity (editing, reading, running tests or git, searching, reading the web, starting a helper, waiting), its monitor header shows the real phrase, the report card has a Now and Earlier timeline, and "what are you doing" is answered from it. Local sessions without the presence hook get their phrases from tool names in their own transcripts, through hook.activity(), and those phrases are never published. Reviewer change: Codex had removed the remote agents' summaries from handoff notes, the merge log and pause detection; they are restored. Checked on the live server: real phrases for this session, no page errors.

Next: docs/plan/codex-brief-backend-use-cases.md, so talking, asking, stand-ups and feedback reach the agents through the presence hook and their answers come back.

## Real use cases merged

codex/backend-use-cases is merged. A message typed to any robot goes into that agent's mailbox in ~/.puppet-master/relay/mailbox; the presence hook hands it to the session at its next step (PostToolUse, UserPromptSubmit) or keeps it from stopping (Stop), once, at most three at a time, framed as a teammate's request that the owner's instructions outrank. The agent answers with spikes/presence/reply.py --id <id> "answer", and the page shows Queued, Delivered or Answered. Questions get the instant published answer and then the agent's own. Stand-up actions go to every active agent with an answer counter. Friends' messages arrive through the sealed room, at most ten a minute, and can be refused with PM_ACCEPT_FROM_FRIENDS=0. Reviewer change: one fixed relay folder instead of the temp folder, so the hook and the server always agree. Checked: check_relay.py passes; on the live server a message typed in the page reached this session's mailbox and its reply.py answer turned the state to Answered.

Still needed for live delivery to sessions: the owner's approval to create the room key and run spikes/presence/join.py, and Developer 2 doing the same on their side.

## The room is open on Developer 1's side

With the owner's approval in this session, the room key now exists on Developer 1's computer (outside the repository, private) and the presence hook is installed in this project's ignored personal settings. The server publishes Developer 1's roster sealed to the talk branch; decrypted locally it holds only hook phrases and commit subjects. The hook delivered a queued office message into this session on its own.

For Developer 2 to join: get the room key from the owner privately (never through the repository), save it as ~/.puppet-master/room-key with chmod 600, pull this branch, run `python3 spikes/presence/join.py` in the project folder their sessions use, check that `.claude/settings.local.json` is ignored by git there, open each running session's /hooks menu once to accept the hook, and start `PM_SIDE=developer-2 python3 spikes/animation-preview/serve.py`. Their page is then http://127.0.0.1:5178.
