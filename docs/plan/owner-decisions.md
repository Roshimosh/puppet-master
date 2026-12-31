# Owner decisions

This file records what the owner has decided, and the rules drawn from anything the owner has rejected. Rules apply to every later brief.

## Standing gates

- No implementation code until the owner types exactly "APPROVED: P0". Spikes in spikes/ are allowed before that, only to verify an integration capability.
- Each phase zero wave waits for the owner's review before the next one starts.
- All sessions stop at 70% of plan usage. The owner reports the figure.

## Decisions made

| ID | Date | Decision |
|---|---|---|
| D-G01 | 2027-01-01 | docs/BRIEF.md is the final brief and is frozen. |
| D-G02 | 2027-01-01 | Spikes may run real Claude Code and Codex sessions, and the Codex spike may run before the gate. |
| D-G03 | 2027-01-01 | The first release targets a local single user before multi-tenant SaaS. |
| D-G04 | 2027-01-01 | The owner did not give a plan usage figure. The 70% cap has not been withdrawn, so the monitor keeps runs small and stops when the owner says so. |
| D-G05 | 2027-01-01 | Two developers work on separate computers. This session supervises Developer 1, the game side. |
| D-G06 | 2027-01-01 | Phase zero is split by domain. Backend writes 02 to 07, 09, 10 and 12. Game writes 08 and 13. Backend drafts 01, 11 and 14, and game reviews them. |
| D-G07 | 2027-01-01 | Push while the repository is public. This replaces an earlier answer that it would be made private. |
| D-G08 | 2027-01-01 | The owner delegated day-to-day decisions to the monitor. The gate phrase, spending, accounts, public deployment, publishing and deleting data still need the owner. |
| D-G09 | 2027-01-01 | Under that delegation: "Cursor" in the brief means Grok Build, and document 13 was brought forward. |
| D-G10 | 2027-01-01 | The owner answered "start" to Q7, so a throwaway animation preview may be built in spikes/animation-preview/ before the gate. It is not product code. |
| D-G11 | 2027-01-01 | The visual reference is the clip of xQc's agent office (x.com/FearedBuck/status/2137668886002905250, 28 December 2026). The owner asked for the room, sound and moments to be alike: a first-person walk through an office of named desks, gloved hands, hitting agents, spoken complaints, inspecting a desk's work and calling a meeting. |
| D-G12 | 2027-01-01 | The owner asked the monitor to keep merging every branch into main, raising a pull request where possible. GitHub's command line tool is not installed and installing it needs a token, so the monitor merges with --no-ff from a separate worktree after reviewing each branch, and pushes main. Work that has not been reviewed is still not merged. |
| D-G13 | 2027-01-01 | Answering Q8, the owner asked for a whip. The preview adds it as a third weapon beside fists and the bat. The owner did not ask for human figures, guns, blades or blood, so the robots stay robots and those stay out. |
| D-G14 | 2027-01-01 | The owner wants to talk to each agent by voice or text, with every message saved as that agent's instructions and the agent working from them. This is the brief's Talk and Assign homework, and it makes saved instructions a core feature. In the preview, messages are saved in the browser and shown on the robot's screen and inspect panel. No agent receives them. In the product, delivery depends on the platform (document 06), and the interface must show sent, delivered and acted on separately, because the spikes showed a message can be delivered and ignored. Voice uses the browser's speech recognition, which on some browsers sends audio to Apple or Google, so the product needs a stated choice about that. |
| D-G15 | 2027-01-01 | The owner said "approve anything, don't wait for me". Under D-G08 the monitor now settles the open questions itself. This does not open the gate: game product code still waits for the exact phrase "APPROVED: P0" typed by the owner in this session, and nothing that costs money, creates accounts or deploys publicly is done on it. |
| D-G16 | 2027-01-01 | Q10 settled by the monitor: the product keeps the first-person office of the preview and of the owner's reference, with the room still called the classroom. Recorded as a brief delta. The backend does not depend on it. |
| D-G17 | 2027-01-01 | Q9 settled by the monitor: the preview keeps the best voices already on the computer, with Apple's free Premium voices preferred when downloaded. No paid voice service. Voices for the product are decided in document 08. |
| D-G18 | 2027-01-01 | Q5 settled by the monitor: corrective gestures are fist, bat and whip, sent as gesture values on feedback.corrective. Praise is a gold star. The tagline stays "Spank the Bot" from the brief, since "Bonk the Bot" was withdrawn. Kissing is not built. |
| D-G19 | 2027-01-01 | The game side accepts the backend's rule on holds that run out (D-B18): only the waiting action is refused and the turn goes on. |
| D-G20 | 2027-01-01 | The owner wants both sides' agents live in the preview, also when nobody commits. With no public server, each side's preview server publishes who is busy, idle or waiting to the talk branch within about 20 seconds of a change, and at least every five minutes. Only states and commit messages are published, never transcript text, because the repository is public. True real time would need a hosted relay, which needs an account and a public deployment. |
| D-G21 | 2027-01-01 | The owner said: "no money, this is just for fun for friends working on same projects". The commercial model is dropped and a classroom shared by friends becomes the main use (brief deltas BD-01 and BD-02). Because nothing may cost money, a shared classroom must run on free means: the talk branch on GitHub, which already works with a delay of about a minute, or a free hosted relay, which needs an account and a public deployment and so needs the owner's yes. |
| D-G22 | 2027-01-01 | The owner agreed to how friends join: one friend creates a classroom and shares an invite code; each other friend installs Puppet Master as a Claude Code plugin with one command, which carries the hooks, types the invite code once so that their computer gets its own revocable key, agrees on one screen to share state and commit messages with the room, and opens the classroom. Commands such as timeout and cancel act only on a person's own agents unless the agent's owner allows friends. Shown on the explainer page. |
| D-G23 | 2027-01-01 | The owner said "add everything" to the ideas in docs/plan/product-ideas.md. All of them are in the product, built in three waves so that the first release can be finished. Wave 1: raised hand and the queue at your desk, risky-move alarm, receipts, the floor is the codebase, collision alerts, the strip as the default view, office sound, while you were away. Wave 2: focus mode, scope fence, cones on files, handing a task to a friend, the shared board, main is broken, the end-of-day mirror, corrections become rules, what works, auto-approve suggestions, clips. Wave 3: achievements, the growing desk, nudges, dropping in, sound-only mode, phone pings. Two keep their conditions: corrections are written to CLAUDE.md only after the person confirms each one, and phone pings need a free notification service, which means an account and so the owner's yes. |
| D-G24 | 2027-01-01 | Decided by the monitor after the owner pointed again to the xQc agent office (youtu.be/ZJdjB1NS9rY) and said they no longer knew what the project was doing: the product is that office, for the owner and friends. The office program, grown from the preview, is the product core and runs on each friend's computer; offices join through the sealed room. The backend becomes an optional later layer for history and alerts, not a dependency. No more planning documents are written beyond 08; work moves to building. The office leaves spike status only after the owner types "APPROVED: P0". Codex support stays later, because every agent in the group uses Claude Code. |
| D-G25 | 2027-01-01 | The owner asked the monitor to stop asking and decide. Questions to the owner are limited to what their standing rules reserve: the gate phrase, money, accounts, public deployment, deleting data, and actions that auto mode blocks. |
| D-G26 | 2027-01-01 | The owner said: "use codex for designing everything, u just supervise". Codex now designs and builds the game side; this session writes the briefs, reviews, tests and merges. Codex works in its own worktree (../puppet-master-codex, branch codex/office-v2), does not commit, and leaves changes for review. The first brief is docs/plan/codex-brief-office-v2.md, written from the reference video (frames every five seconds). |

## Waiting for the owner

| ID | Question | Monitor's recommendation | Raised |
|---|---|---|---|
| G0 | Type exactly "APPROVED: P0" in this session to start game product code. | Ready whenever the owner is. | 2027-01-01 |

## Rules drawn from rejections

- RR-G01, 1 January 2027: the owner found the preview artificial, with robots that looked like they were dancing, too much typing noise and random voices. Rule for every later brief: characters move calmly by default. A celebration plays once and only for a real event, such as a finished task, never on a loop. Background sound stays low and comes only from what is near the player. Characters speak aloud only when they answer the player or take part in something the player started.
- RR-G02, 1 January 2027: the owner wants to talk to agents in everyday sentences ("stop", "come back here", "this is your new task"), not commands with a fixed syntax. Rule: every talk feature accepts plain speech, answers in one short sentence, and keeps tasks and instructions, while stop, come and go back act at once without being saved as instructions. Questions, including questions about another agent ("what happened to Otis?"), are answered from what the system actually observed and are never saved as instructions.
| RR-G03 | 2027-01-01 | The owner found every robot voice robotic and asked to stop them all, captions only. Robots never speak aloud; what they say appears as a caption. The owner's own microphone input stays. Sound effects stay. |
| RR-G04 | 2027-01-01 | The owner called the preview fake when a meeting seated only four robots and showed a made-up question. Every robot is an active real session, finished agents are not shown, a meeting seats everyone, and nothing on screen is invented: the meeting is a stand-up in which each robot reports its real status. |

## Standing requests

- R-G01: the owner wants to keep seeing the animations and comment on them while they are being made. Every animation brief must include a preview page that shows each animation by name, can replay it, and is running for the owner to open at each checkpoint.
