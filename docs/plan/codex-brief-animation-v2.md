# Brief for Codex: animation v2

Written by the game session manager on 1 January 2027. The owner asked: "make the animations a lot better, like a lot better". Codex designs and builds; the supervisor reviews, tests and merges. This file is the whole task.

## Where you work

- Only in this worktree, on branch codex/animation-v2, and only in spikes/animation-preview/robot.js, clips.js and, for lighting only, world.js. Another Codex job is changing main.js and index.html at the same time in a different worktree, so do not edit main.js or index.html. If you need a hook in main.js, describe it in your report instead.
- Do not commit. Do not touch the network, other folders, git remotes or any settings. No new dependencies; three.js's own addons in node_modules/three/examples/jsm are allowed.
- To look at your work, run `PM_PORT=5198 PM_RELAY=/tmp/pm-anim python3 serve.py` from spikes/animation-preview and open http://127.0.0.1:5198; press L for the animation list. Stop it when done.

## What exists

robot.js builds a toy-like robot from primitives (head with a drawn face screen, torso, arms and legs solved with two-bone inverse kinematics) and runs scripted clips, knock-downs with a small rigid-body ragdoll, and getting up. clips.js holds every clip as a pure function of time that returns a pose (hip offsets, lean, head angles, hand and foot targets) and a face (eyes, mouth, look, blink). Clips: sit, wait, work, stuck, celebrate, dazed, walk, stand, and the hit reactions. Read both files and the parts of main.js that call play(), knock(), recover() and rising().

## What is wrong today

The motion reads as stiff and floaty: limbs move on single sine waves, nothing has weight, clips switch with a short blend, the walk slides, typing is a uniform bounce, idle robots loop visibly, heads do not look at anything, and the owner earlier saw robots "dancing". The reference (a clip of an agent office where every employee is a real coding agent) has calm, believable office people.

## What to build

1. Weight and timing everywhere: anticipation before big moves, overshoot and settle after, ease curves instead of plain sines, offsets between body parts so the hips lead and the head follows. No looping that a viewer can spot: vary idle details with slow noise seeded per robot.
2. Sitting: settled posture with the back against the chair, occasional weight shifts, a hand that rests on the mouse or the desk, feet planted. Breathing small and slow.
3. Working (typing): hands on the keyboard with uneven, bursty typing (short bursts, pauses, a glance from screen to keyboard now and then, a reach for the mouse every so often). Head steady on the screen with small saccades. Must look like concentrated work, never dancing.
4. Waiting (it needs the person): leaned back, hands behind the head or arms folded, glances toward the aisle, a check of the wrist. Clearly different from working at a glance, also seen from behind.
5. Stuck (the same step keeps failing): leans in, rubs its head, hands off the keyboard, a small slump, then tries again. Subtle, not comic.
6. Finished: one small, satisfied gesture (a nod and a short fist pump), then back to calm sitting. It plays once per real event; main.js decides when.
7. Walking: heel to toe with planted feet that do not slide (match stride to speed), hip sway and counter-swinging arms, a slight bob, and turning that starts with the head.
8. Standing in meetings: weight on one leg, small shifts, hands loose or clasped, head turns toward whoever is speaking if main.js passes a target (add an optional look-at target to the pose system and describe the hook).
9. Hit reactions: directional (from the side of the hit), a sharp recoil with follow-through and a recovery, distinct for fist, bat and whip. The bat knock-down and the get-up: the get-up should push off the floor with the hands in stages, not float up.
10. Transitions: blend between any two clips over a duration that suits them (sitting down and standing up need real transition motions, not a crossfade).
11. Faces: blinks at natural intervals, eyes that move before the head, expressions that match the state (focused while working, bored while waiting, frustrated while stuck, pleased once when finished, hurt when hit).
12. Optional, if time allows, lighting in world.js: softer shadows and a little ambient occlusion or bounce, without dropping below 60 frames per second on a laptop.

## Rules that are not negotiable

- Calm (RR-G01): no dancing, no big idle loops, nothing that suggests an event that did not happen.
- Keep robots, not humans (D-G13). No guns, blades or blood.
- Keep every exported name and the shape of the pose and face objects that main.js uses, or add to them without breaking existing callers.
- 60 frames per second with eight robots on a laptop, no console errors.

## When you finish

Print a short report: what you changed and why, which files, how you checked it, and any hook main.js needs.
