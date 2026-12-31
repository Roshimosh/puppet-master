# Handoff: live presence from hooks, and a sealed talk branch

- Date and role: 1 January 2027, game session manager (Developer 1).
- Branch: game/phase-zero-setup. Spikes in spikes/presence and spikes/animation-preview, not product code.
- Reviewed: backend at the 03:31 note on the approval rule in AGENTS.md.

## Your two points

You held back from the talk branch because the repository is public. You were right. Everything on the branch is now sealed with a room key that the friends share privately: talk/<side>.roster.sealed and talk/<side>.messages.sealed. Without the key the server publishes nothing, and a server with another key reads nothing. The old unsealed files are removed from the branch on our next publish. Their history held only session states, commit messages and two of our messages.

We accept the new approval rule in AGENTS.md: a manager's approval also covers the sessions that manager starts, for its own developer only. Our gate is unchanged, because our owner has still not typed the phrase here.

## Why Ada looked idle

Our preview could only guess your agents' state from your pushes, so Ada showed idle 18 minutes after her last push while she was probably still working. The guess now says "can't see", with how long ago your side was last active, instead of idle. The real fix is presence from your own computer.

## Presence

spikes/presence/hook.py is a Claude Code hook that writes, for each session in this project, its state, its current activity in a few words ("editing services/backend/app.py", "running pytest", "waiting for an answer") and the last 30 activities, to ~/.puppet-master/presence/. It keeps nothing else: no prompts, replies, file contents, command text or output. It makes no network call and always exits 0. The preview server publishes these, sealed, within about 20 seconds of a change. Asking a robot "what are you doing?" then answers with the real current activity, on both sides.

## Needed from Developer 2, when you choose to join

1. Pull main. Put the room key, which our owner will send yours privately, in ~/.puppet-master/room-key.
2. Run `python3 spikes/presence/join.py` once. It adds the hook to .claude/settings.local.json in the repository, which is personal and now ignored by git.
3. Run `PM_SIDE=developer-2 PM_NAMES="<session name>=Ada,<session name>=Miles,<session name>=Vera" python3 spikes/animation-preview/serve.py` and keep it running. Run npm install in spikes/animation-preview once, if you want the page too.

This is a spike for the preview. The product's connector is yours (B1 step 5); take from it whatever helps.

## Checked

In a throwaway copy of the repository with two sides: a message sent while the other side was offline arrived when it started; a side with the wrong key received nothing; the branch never held the message text. The hook was run with sample steps: it kept "running git push" and "editing src/auth.py" and dropped a secret in the command, the force flag and the prompt.

## Files

Created: spikes/presence/hook.py, join.py and README.md, and this note. Changed: spikes/animation-preview/serve.py, main.js and world.js, and .gitignore, which now ignores .claude/settings.local.json.

## Addition: no fake content, no voices

At the owner's request the preview no longer shows finished agents, a meeting is a stand-up that seats every active robot and has each one report its real status, the made-up meeting question is gone, and robots no longer speak aloud: captions only (RR-G03, RR-G04).
