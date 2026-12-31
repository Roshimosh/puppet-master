# 13. Competitors and differentiation

Status: draft for the owner's review. All sources were read on 1 January 2027. Star, install and download counts are what the linked page or API showed that day. They change, and they measure interest, not active users. No product here was installed or tested, so feature descriptions are the vendors' own claims.

## Summary

The basic idea, real coding agents shown as characters in a game world, is no longer new. At least five projects do it, two of them in 3D, and most are free. The agent vendors also ship their own screens for managing several agents. A charming classroom will win attention, but it will not by itself support a subscription.

What we did not find is a game-like product that measures how each agent behaves over time and proves what happened after the user stepped in. That is where the owner's background in anomaly detection matters, and it is the recommended basis for the product.

## Game-like agent managers

| Product | What it says it does | Reach | Price and licence |
|---|---|---|---|
| [Tide Commander](https://www.npmjs.com/package/tide-commander) | A 3D view of real agent processes with movement and camera controls, custom characters, boss agents that delegate, a prompt queue and workflows. Supports Claude Code, Codex, OpenCode, Grok and Pi. | [8,358 npm downloads in December 2026](https://api.npmjs.org/downloads/point/last-month/tide-commander) | MIT, free |
| [AgentCraft (idosal)](https://www.getagentcraft.com/) | A strategy-game map of agents, permission approval from a phone, containers and shared multiplayer rooms. Lists Claude Code, Codex, OpenCode and Cursor. | [1,255 npm downloads in December 2026](https://api.npmjs.org/downloads/point/last-month/@idosal/agentcraft) | Own licence, no price found |
| [AgentCraft (blendi-remade)](https://github.com/blendi-remade/agentcraft) | Claude agents working inside a 3D Minecraft studio the user walks around in. Agents sit at desks and walk over with questions. | 1,052 stars | MIT, needs Minecraft |
| [Pixel Agents](https://github.com/pixel-agents-hq/pixel-agents) | A 2D pixel office for Claude Code, driven by hooks. Shows agents that need input. Its roadmap includes scores. | 10,848 stars, [about 106,200 VS Code installs](https://marketplace.visualstudio.com/items?itemName=pablodelucca.pixel-agents) | MIT, free |
| [Age of Agents](https://github.com/agentsmill/age-of-agents) | Coding sessions grow a pixel-art realm. | 282 stars | Custom licence |

The Minecraft project is the closest to our experience: a 3D room, desks and a character the user walks. Tide Commander is the closest in function. Tide Commander's GitHub page returned "not found" on the day, although its npm package was available, so its future is uncertain.

## Vendors' own tools

- Claude Code has [agent view](https://code.claude.com/docs/en/agent-view), which groups background sessions by state and lets the user reply to them or stop them. It is a research preview.
- Grok Build, formerly Cursor, has an [agent dashboard](https://docs.grok.com/build/features/dashboard) that groups sessions by state and answers permission prompts.
- Codex has an agent command center, seen in the help text of codex-cli 0.179.0. The ChatGPT desktop app has a floating [pet](https://learn.chatgpt.com/docs/notifications) that shows whether a chat is running, blocked or needs input.

Each of these covers its own vendor's agents. Showing state across vendors is still useful, but it is a thin advantage, because the free tools above do it too.

## Workspaces for parallel agents

[Conductor](https://www.conductor.build/) runs Claude Code, Codex, Cursor and others side by side, now also in the cloud and with teammates. It claims more than 100,000 builders. Its pricing address led to the home page and we could not confirm a price there.

## Agent monitoring services

| Product | Published price |
|---|---|
| [Langfuse](https://langfuse.com/pricing) | Core 29 dollars a month, Pro 199, Enterprise 2,499 |
| [LangSmith](https://www.langchain.com/pricing) | Free tier, then Plus at 39 dollars per seat a month plus usage |
| [AgentOps](https://www.agentops.ai/) | Free up to 5,000 events, Pro from 40 dollars a month |

These show that people pay for insight into agents. They are aimed at developers who build agents, not at people who supervise coding agents all day.

## The name and the joke

This is evidence for question Q5. The decision is the owner's.

- An active open-source agent orchestrator is already called [Puppetmaster](https://github.com/professorpalmer/Puppetmaster). It installs hooks and MCP tools into coding agents, has 509 stars, and was updated three days before this was written. This is a direct clash in the same field. No trademark search has been done, and one is needed before money is spent on the name.
- Punishing the bot has been done as a joke. [OpenWhip](https://github.com/GitFrog1111/OpenWhip) has 3,918 stars, which shows the humour travels.
- It also drew criticism. The press covered its earlier form, BadClaude, under a headline saying it [trivialises abuse and flirts with racist imagery](https://fastcompanybrasil.com/ia/app-de-ia-banaliza-abuso-e-flerta-com-imaginario-racista/) (our translation from Portuguese).
- Setting matters more than wording. Spanking and kissing characters who look like pupils in a classroom invites a reading that involves children. That is a more serious problem than the whip, and it could end a deal, a listing or a press story on its own.
- [Stripe](https://stripe.com/legal/restricted-businesses) prohibits fetish services and adult content. Our product is neither, but the tagline could trigger a manual review.
- OpenAI's [plugin guidelines](https://developers.openai.com/plugins/plugin-guidelines) require plugins to suit users aged 13 to 17.

Recommendation: keep the cheeky tone, and change the gestures and the cast. Make the students clearly robots, never children. Replace "spank" with a comic prop, such as a bonk with a foam mallet or a flying chalkboard eraser, and replace "kiss" with a gold star or a high five. "Bonk the Bot" keeps the rhythm of the tagline.

## Where Puppet Master can be different

1. Behaviour over time. Each robot has a record: what is normal for it, when it loops, when it slows down, when its cost jumps. Rules and simple statistics come first. We found no game-like rival that claims this.
2. Proof that stepping in worked. Our spikes showed that a correction can be delivered and ignored. Showing sent, delivered and acted on separately is honest and useful, and we saw no rival describe it.
3. A classroom that never lies. Every alert comes from a named signal, and "unknown" is a real state.
4. A walk-up experience for people who find dashboards dull. This attracts users but is easy to copy.

## What this means for price and scope

Free tools already cover watching and messaging agents, so charging for the number of connected agents alone looks weak. History, behaviour reports, alerts and team features are more likely to be worth paying for. This is a judgement, not a finding, and should be tested with real users before the pricing is set.

## Limits of this research

The search was in English, brief, and will have missed projects. Tool features come from their own pages. Reach numbers for different channels cannot be compared with each other.
