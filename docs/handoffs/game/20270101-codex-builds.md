# Handoff: Codex builds the game side, the manager supervises

- Date and role: 1 January 2027, game session manager (Developer 1).
- Branch: game/phase-zero-setup.

Our owner asked for Codex to design and build everything on the game side, with this session supervising (D-G26). Codex works in its own worktree on branch codex/office-v2 and never commits; this session reviews, tests and merges its work. Its first brief, docs/plan/codex-brief-office-v2.md, comes from going through the reference video frame by frame: report cards with history, a meeting talk bar (progress, blockers, code review, challenge, praise), hit reactions, a directory, and monitors that show each agent's real current activity.

Files: docs/plan/owner-decisions.md, docs/plan/codex-brief-office-v2.md and this note.

## Addition: a second Codex job for animation

The owner asked for much better animation. A second Codex job works in ../puppet-master-codex-anim on branch codex/animation-v2, limited to robot.js, clips.js and lighting in world.js, from docs/plan/codex-brief-animation-v2.md: weight and timing, bursty typing, a readable waiting pose, a subtle stuck pose, planted-foot walking, directional hits, staged getting up, real sit and stand transitions, and expressive faces.
