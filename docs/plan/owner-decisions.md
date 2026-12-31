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

## Waiting for the owner

| ID | Question | Monitor's recommendation | Raised |
|---|---|---|---|
| Q8 | The reference shows human-looking workers, a pistol, an axe, a hand saw and blood. The preview uses robots, fists and a baseball bat, with bolts instead of blood. Should it go further? | Keep robots, fists and the bat. Guns, blades and blood on human figures would be the most damaging thing for payments, stores and press, for the reasons in document 13. | 2027-01-01 |
| Q5 | Names and animations of "spank" and "kiss", and the tagline. | Robots instead of pupils, a foam mallet or eraser instead of spanking, a gold star instead of kissing, and "Bonk the Bot". Evidence in document 13. | 2027-01-01 |

## Rules drawn from rejections

None yet.

## Standing requests

- R-G01: the owner wants to keep seeing the animations and comment on them while they are being made. Every animation brief must include a preview page that shows each animation by name, can replay it, and is running for the owner to open at each checkpoint.
