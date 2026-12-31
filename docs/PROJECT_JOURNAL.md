# Project journal

## 1 January 2027: setting up

The monitoring session started in an empty repository. The owner's instructions still had a placeholder where the path to the brief belonged, and no brief was in the repository. The text was found in the earlier session where the owner had pasted it to have the monitor instructions written. It was copied word for word into docs/BRIEF.md, and the owner has been asked to confirm that it is the final version.

The brief was read in full. The planning files in docs/plan/ were created, and phase zero was divided into five waves in the order the owner set.

Two problems came up before the first commit. The GitHub repository is public, so a push would have published the whole brief. The machine's git email is also a personal address, which the owner wants kept out of commits. Nothing has been committed or pushed. The first question waits for the owner, and commits will use a GitHub noreply address.

No assessment work has started, and the owner has made no decisions yet.

## 1 January 2027: spikes, and a second developer

The owner confirmed the brief, allowed spikes, and chose a local single-user first release. The monitor read the current official documentation for Claude Code, Codex, Grok Build and ChatGPT plugins, and ran small spikes against Claude Code and Codex. The results are in docs/handoffs/game/20270101-integration-research.md.

The most useful result was a failure. In the first feedback test the correction reached Claude and Claude declined to follow it, saying it came from a tool result and not from the user. Later trials with clearer wording were followed almost every time, except when the correction was delivered as the reason for refusing a tool call. The product must therefore treat "delivered" and "acted on" as separate facts.

Two mistakes were made in the spikes. One check looked for a word in a log that also contained the question, so it proved nothing, and it was rewritten to read the assistant's own reply. Another test failed because two runs started in the same second used the same folder, and it was fixed and run again.

During this work the owner announced that two developers will build the product on separate computers, each with a session manager. The owner assigned this session to the game side and split phase zero by domain. The integration documents this session was preparing now belong to the backend manager, so the research was handed over instead of being written up twice. The owner also decided to push while the repository is public.

## 1 January 2027: first push, and the competitors

The first push failed because Git had no sign-in over HTTPS. The owner's SSH access worked, so the repository now uses it, and both branches are on GitHub.

The owner delegated day-to-day decisions to the monitor, which brought document 13 forward. It found that agents shown as game characters already exist, mostly free, and that another agent orchestrator is called Puppetmaster. The draft recommends building on behaviour over time and on proof that a correction worked.

The owner asked to keep seeing the animations so that they can comment on them. None exist yet. The request is recorded as a standing rule for every animation brief.

## 1 January 2027: the animation preview, and the other sessions

The owner said "start" to the throwaway animation preview, then gave a reference: a 49-second stream clip of xQc walking through a 3D office of AI agents. In it he calls a meeting, takes weapons from an armory, hits the agents, who complain about calling human resources, and opens a desk's work panel. The owner asked for the room, the sound and those moments to be alike. The first version, a single robot at a school desk, was replaced the same hour with a first-person office: eight cubicle desks with name signs, blue carpet, ceiling panels, wood slats, a glass-walled meeting room with a "Call a meeting" podium, gloved hands, fists and a baseball bat.

The robots stay robots, and the bat knocks out bolts instead of blood. The reference's pistol, axe and saw were left out. That is the monitor's call, raised with the owner as Q8, for the reasons in document 13.

All sound is generated in the browser. The robots speak through the computer's own voices. When the owner asked for voices that sound human, the joke voices macOS ships were excluded and the pitch was set close to normal.

Checks in WebKit through Playwright: 60 frames a second at 1440 by 900 in walking mode, one canvas, no console errors and no horizontal overflow at either 1440 by 900 or 390 by 844. One apparent bug, robots not leaving the meeting, came from the test itself: walking robots pushed the test's player off the podium before it pressed E. A direct test confirmed the meeting starts and ends, and the podium now reaches 2.4 metres so passing robots cannot push the player out of range.

An untracked mp3 in the repository root turned out to be the owner's commit and push sound. The simulator session installed it in the shared git hooks folder at the owner's request, and the hooks only play it. The preview briefly used it as the bat sound and stopped as soon as its owner was known.

The session that called itself "Backend session" on this computer is the simulator session. The backend manager works on the other computer. The backend side pushed its planning files, accepted the ownership proposal and took documents 02 and 03. Its worker brief fixes gRPC and a stack with Neo4j, LangGraph and Amplify before document 04 has compared options, and the game side asked for both to be argued in 04.

## 1 January 2027: whip, quieter sound, talking to robots, and the first merges

The owner asked for a whip. It is the third weapon. The lash is simulated as a chain, so it trails and curls, and it is cracked with the wrist so the arm does not block the view. The owner found the sound robotic, then too busy. Beeps were replaced by impacts, clicks and cracks built from noise. Typing is heard only from the nearest robot within a few steps, and robots speak aloud only when they answer the owner or talk in a meeting. The voices still sound synthetic, because this computer has only Apple's basic voices. Q9 lists the ways to get human ones.

The owner asked to talk to the robots by voice or text and have each message kept as that robot's instructions (D-G14). The preview saves them in the browser and the robot acts them out. No agent receives anything. The backend was asked to design delivery in document 06.

The owner asked for every branch to be merged into main (D-G12). Without GitHub's command line tool, the monitor merges reviewed branches with --no-ff from a separate worktree. A permission check refused the first attempt to record this and the owner allowed that one command.

The "Backend session" on this computer confirmed it is the simulator session. The backend manager is on Developer 2's computer and is followed through its notes. The backend dropped gRPC, Neo4j and the rest from the first release, which now uses Python, FastAPI, PostgreSQL and WebSocket, and withdrew the seven state names. Its working draft has eight states.
