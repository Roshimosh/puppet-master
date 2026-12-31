# Product ideas: why anyone would open Puppet Master every day

Written by the game session manager on 1 January 2027, at the owner's request, after the owner said the product still felt unfinished and that they would not use it themselves. The owner said "add everything", so every idea here is decided (D-G23), in the three waves at the end.

## The problem with the current idea

Walking around a 3D room to look at agents is fun twice. After that a terminal says the same thing faster. A product people keep open has to do something the terminal cannot, and it must cost less attention than it saves.

## What people running several agents actually struggle with

1. Attention. Which of five sessions is waiting for me, which is looping, which finished ten minutes ago.
2. Trust. Did it do what it said? Did it run the tests, or only claim to? Did it touch files it should not have, or run something dangerous?
3. Coordination. Friends on one project, each with agents, step on each other: the same file, the same branch, the same task done twice.
4. Getting better. The same mistakes come back, and nobody can see which instructions work.
5. Loneliness. Coding with agents is solitary. Friends make it a shared activity.

Puppet Master's unfair advantage is that it sees every step of every session, across friends, live, and that it has a room in which those steps can be placed in space.

## The core loop

Agents work. The room stays quiet and tells you only what matters: a hand raised, a risky move, a collision. You act with one click. At the end of the day a short mirror shows how the day went. Corrections turn into project rules, so the next day goes better. Friends share the room, which turns all of this into something social.

The measure of success is simple: minutes that agents spent waiting on a person, and incidents prevented. Not hours spent in the room.

## Ideas, by problem

Each idea names the real signal it needs. "Hook" means data the planned connector already collects at the basic level (document 10), unless stated otherwise.

### Attention

| Idea | What it is | Real signal |
|---|---|---|
| Raised hand | A robot that needs you stands and waves, says why in one line ("I need you to approve git push"), and one click brings its terminal forward. | PermissionRequest, Elicitation, question tool. The reason text is at the details level. |
| The queue at your desk | Robots that need you walk over and line up at your desk, oldest first. You see the backlog as people waiting, and clear it one by one. | Same as above, ordered by waiting time |
| Office sound as a status channel | Soft typing when agents work, silence when they are idle, a chair creak when one gets up to queue. You can tell how things are going without looking. | Working, idle and waiting states |
| While you were away | Back from a break, each robot gives a one-line report of what happened, starting with anything that needs you. | Timeline and moments since you last looked |
| Focus mode | Non-urgent news waits; only raised hands and risky moves break through. | States and signals |

### Trust and safety

| Idea | What it is | Real signal |
|---|---|---|
| Risky-move alarm | When an agent is about to force-push, delete a folder, drop a table or edit .env, its robot reaches for a big red button, the call is held, and you allow or refuse it. The only real protection here, because a hook can hold a call. | PreToolUse with the program and action lists. Needs a list of dangerous actions added to document 10. |
| Scope fence | Tell a robot "only touch src/auth". If it edits outside, it is flagged, and if you choose, held. | PreToolUse file paths inside the project |
| Receipts | Every finished task gets a receipt: files changed, tests run and their result, commands run. "Said done, never ran the tests" stands out at once. | PostToolUse, exit codes, the program and action lists |

### Coordination between friends

| Idea | What it is | Real signal |
|---|---|---|
| The floor is the codebase | The room's layout follows the project's folders. A robot walks to the area it is editing. Two robots in the same corner means two agents in the same code. This is what finally makes the 3D room useful. | File paths inside the project |
| Collision alert | Your agent and a friend's agent change the same file or branch: both robots turn to each other, and both people get one line. Conflicts are caught before they are written. | File paths and branch, from both sides |
| Cones on files | A robot that is working on a file leaves a cone on it, visible to friends' robots and people. | File paths |
| Hand a task to a friend's agent | Drag a task from your robot to a friend's robot. It arrives as a request that the friend accepts or declines. | Saved tasks (document 06) and the talk channel |
| Shared board | Tasks on the classroom wall, picked up by robots, across friends. Nobody does the same thing twice. | Tasks |
| Main is broken | When a merge breaks the build, a red light comes on over the desk of whoever merged. When it is fixed, everyone's robots relax. | A check named in the task, or CI later |

### Getting better

| Idea | What it is | Real signal |
|---|---|---|
| The end-of-day mirror | A 30-second replay: what got done, where agents looped, how long they waited on you and for what, which corrections helped. "Your agents waited 47 minutes for you today, mostly on approvals." | Timeline, states, feedback history |
| Corrections become rules | Spank a robot for the same mistake twice, and Puppet Master offers to write it into the project's CLAUDE.md, which every agent of every friend reads. It does not retrain the model; it changes the instructions, which is honest and works. | Feedback history, with the owner's consent before writing |
| What works | Which kinds of instructions finish first time, and which lead to loops. | Tasks, signals and outcomes |
| Auto-approve suggestions | "You have approved npm test 40 times. Allow it always?" Fewer raised hands next time. | Permission requests and answers |

### Fun with friends

| Idea | What it is | Real signal |
|---|---|---|
| Moments worth clipping | Confetti when tests pass, a groan at the third identical failure, sulking after a hit, applause when a friend's work merges. Only ever on real events. The last ten seconds can be saved as a clip. | Moments and signals |
| Achievements for good habits | "No force-push this week", "tests passed first time", "nobody waited on you for over five minutes". Never for tokens spent or hours worked, which would reward waste. | Signals and timeline |
| Desk that grows | Merged work earns desk decorations and robot paint. Cosmetic only. | Merges |
| Nudge a friend | Throw a paper ball at a friend's robot to get their attention. | Talk channel |
| Drop in | Visit a friend's room as a ghost and watch, without being able to act. | Shared classroom |

### Forms of the product

- A small strip at the edge of the screen by default: one robot face per session, which changes only when something happens. The full room is a click away.
- Sound only, for people who do not want anything on screen.
- A phone notification for a raised hand that has waited too long, later.

## What not to build

- Leaderboards of tokens, hours or lines, which reward waste.
- Progress bars, which no platform can fill honestly (document 05).
- Notifications for everything.
- Animations that do not come from a real event. The owner has already rejected these (RR-G01).
- Walking around as the main way to use the product.

## Build order

Wave 1, the first release for friends: raised hand and the queue at your desk, risky-move alarm, receipts, the floor is the codebase, collision alerts, the strip as the default view, office sound, while you were away.

Wave 2: focus mode, scope fence, cones on files, handing a task to a friend, the shared board, main is broken, the end-of-day mirror, corrections become rules (each one confirmed by the person before it is written), what works, auto-approve suggestions, clips.

Wave 3: achievements, the growing desk, nudges, dropping in, sound-only mode, phone pings (which need a free notification service and so the owner's yes for an account).

## What this asks of the backend

- File paths inside the project and the branch of each session, at the basic level, which document 10 already keeps.
- A fixed list of dangerous actions added to the program and action lists, so the risky-move alarm can recognise them without collecting the command.
- The reason of a permission request, which is at the details level today. A short, fixed category would be enough at the basic level.
- Paths and branches from friends' connectors in one classroom, for collisions.
