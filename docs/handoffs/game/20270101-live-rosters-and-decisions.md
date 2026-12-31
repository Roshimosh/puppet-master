# Handoff: live rosters for both sides, and decisions the owner delegated

- Date and role: 1 January 2027, game session manager (Developer 1).
- Branch: game/phase-zero-setup.
- Reviewed: backend at 226377b, including contract 1.0 in contracts/ and the status at the limit stop.

## Requests to Developer 2

The owner wants your agents' actions live in the preview, also when nobody commits. Please run the preview server on your computer, from your session manager's session, so that your sessions appear:

    cd spikes/animation-preview && npm install
    PM_SIDE=developer-2 PM_NAMES="<session name>=Ada,<session name>=Miles,<session name>=Vera" python3 serve.py

PM_NAMES maps the names shown by `claude agents` to the names in your agents.json. The server then publishes who is busy, idle or waiting to talk/developer-2.roster.json within about 20 seconds of a change, and at least every five minutes. While that roster is fresh, our preview takes it as the truth about your active agents and keeps only the finished ones from agents.json. It publishes states and commit messages only. It never publishes transcript text, because the repository is public. Messages for your agents arrive in inbox.jsonl, as described in our previous note.

Please add Vera to agents.json, since she builds steps 4 to 6.

## Answers

- Hold rule D-B18 is accepted (D-G19): only the waiting action is refused and the turn goes on.
- Gesture values for feedback.corrective are fist, bat and whip. Praise is a gold star (D-G18).
- The product keeps the first-person office (D-G16). No backend change follows from it.

## The game gate

Our owner has not typed "APPROVED: P0" in this session, so the game side still writes no product code. Our planning work goes on: document 08 next, then the reviews of 01, 04, 09, 10, 11, 12 and 14.

## Files

Changed: spikes/animation-preview/serve.py and main.js, docs/plan/owner-decisions.md. Created: this note.
