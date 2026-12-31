# 14. Technical limitations, risks and mitigation strategies

Assessment draft for the owner's review, 2027-01-01, against the frozen brief. Trademark and policy points are factual observations, not legal advice. A lawyer should clear any name before money or publicity goes into it.

## Technical limitations

"Developer 1's spikes" means `docs/handoffs/game/20270101-integration-research.md` on origin/game/phase-zero-setup: small synthetic runs on macOS, not repeated here. Nothing was tested on Windows or Linux.

| ID | Limitation | Basis | Mitigation |
|---|---|---|---|
| L-01 | A correction can be delivered and ignored; as a refusal reason it was followed less often on one model | Developer 1's spikes | Show sent, delivered and acted on separately; do not carry feedback in refusal reasons |
| L-02 | A killed process sends no end event; the last event can be a tool call | Developer 1's spikes | Treat silence as unknown after a set time and cross-check the platform's session list |
| L-03 | Hosted tools such as web search do not trigger Codex tool hooks | Developer 1's research, [Codex hooks](https://learn.chatgpt.com/docs/hooks) | Say in the interface what is not seen; never present a timeline as complete |
| L-04 | A hold ends when the hook times out (600 seconds by default) and the call then goes ahead unless set to block on failure; a failed or unreachable HTTP hook also does not block by default | [Claude Code hooks](https://code.claude.com/docs/en/hooks) | Show the hold's time limit; use block on failure only for rules the user chose |
| L-05 | A call refused for lack of permission gets no matching post-tool event; a turn can end twice when a background subagent finishes late; a prompt event does not prove a person typed | Developer 1's spikes | State machine tolerates missing and repeated events and checks background tasks |
| L-06 | If the connector is unreachable the agent carries on and Puppet Master is blind | Developer 1's spikes | Show connector health and unknown state |
| L-07 | An MCP server sees only its own calls, so ChatGPT and MCP-only agents give little visibility and no control of execution | Developer 1's spikes and research | Mark unsupported honestly; use hooks or SDKs where they exist |
| L-08 | Some routes are preview or undocumented (Claude Code channels and session inbox); Codex users must trust each hook | Developer 1's research | Build on documented hooks; label the rest experimental |
| L-09 | Pause, resume and cancel differ by platform; Cursor cloud cancel is final for that run | Developer 1's research | Offer a control only where verified |
| L-10 | Learned baselines need history that a new agent does not have | Judgement | Rules first, state the warm-up, no statistical alert before it |

## Product and business risks

Ratings are judgement. Developer 1 owns the game and interface, Developer 2 the backend; "Both" means a joint or owner decision.

| ID | Risk | Level | Response | Owner |
|---|---|---|---|---|
| R-01 | Names and theme harm sales, listing or payment review | High | Rename as below before any public page | Both |
| R-02 | Confusion or claim over the product name | High | See "The product name" | Both |
| R-03 | A platform changes hooks or control and breaks capture or commands | High | One adapter per platform, version checks, contract tests against recorded events, unknown when signals stop | Developer 2 |
| R-04 | Vendors and free tools already show and message agents (document 13) | High | Sell history, evidence and alerts across platforms, not the classroom alone | Both |
| R-05 | Listed software may not collect extraneous conversation data (Anthropic directory policy 1E), or take data from chat history or use conversation content to change Claude's behaviour across sessions (1G). The brief asks for persisted feedback in later runs and for activity history | High if listed | Ask whether stored feedback and transcript reading are allowed before building them for a listed plugin. Developer 1's research also reports that unverified organisations cannot list plugins with hooks or a local MCP server, so start with our own marketplace | Developer 2 |
| R-06 | OpenAI's directory requires suitability for ages 13 to 17, limits behavioural profiling and bars selling subscriptions inside a plugin ([guidelines](https://developers.openai.com/plugins/plugin-guidelines), as reported by Developer 1) | Medium | Disclose profiling and give the user control; sell on our own site; settle names first | Both |
| R-07 | Privacy: events and profiles carry prompts, code, paths, secrets and, for some platforms, email addresses; multi-tenant storage can leak across tenants | High | Consent, redact on the user's computer, send no contents by default, drop identifiers, tenant from credentials only, export and delete, tests | Developer 2 |
| R-08 | Performance history is used to judge the people running agents | Medium | No ranking of people; review workplace monitoring law before team features | Both |
| R-09 | Text from agents tries to instruct an evaluating model | High | Treat event content as untrusted; a model supplies evidence and cannot block by itself | Developer 2 |
| R-10 | False alerts teach users to ignore or uninstall | High | Start by watching only, show evidence, let users mark wrong alerts, measure each detection | Developer 2 |
| R-11 | A block or hold stops good work, or a missed problem reassures falsely | Medium | Blocking opt-in per rule with one-step lift; say which detections are active | Developer 2 |
| R-12 | Animation claims more than the evidence | Medium | State animations map to events; reactions wait for confirmation; entertainment looks different | Developer 1 |
| R-13 | Running costs: semantic evaluation uses model calls, and hosted storage grows with events and tenants | Medium | Rules first, model review on demand, per-tenant limits and retention. Ranges belong to document 12 | Developer 2 |
| R-14 | The full brief is large for two developers | Medium | Claude Code first, smallest set of services, later platforms only after it works | Both |
| R-15 | 3D performance and accessibility | Medium | Every action available from panels, reduced motion, budget tested on a phone | Developer 1 |

## The names

The brief fixes "Spank", "Kiss" and "Spank the Bot", so any change is the owner's decision. My advice is to change them. No policy read here bans these words. The risk is that a reviewer, buyer or employer reads them as sexual or as glorifying hitting, and each has discretion.

### What published policies say

| Source, read 2027-01-01 | What it says |
|---|---|
| [Anthropic usage policy](https://www.anthropic.com/legal/aup), effective 2026-12-08, under "Do Not Engage in Cruel, Abusive, or Psychologically Harmful Conduct" | Users may not "Engage in sustained and needless abusive or cruel behavior toward our models" (confirmed in the page's raw text) |
| [Anthropic directory policy](https://support.claude.com/en/articles/13145358-anthropic-software-directory-policy) 1A | Listed software must not facilitate breaking the usage policy |
| [Microsoft Marketplace certification](https://learn.microsoft.com/en-us/legal/marketplace/certification-policies) 100.10 | Excludes sexually explicit content, content that "glamorizes harmful activities in the real world" and content offensive in a targeted country |
| [VS Marketplace and NuGet terms](https://www.nuget.org/policies/Terms) | Bar obscene or otherwise offensive material |
| [Apple review guidelines](https://developer.apple.com/app-store/review/guidelines/) 1.1, 2.3.8 | Exclude offensive content or content "in exceptionally poor taste"; names and icons must suit all audiences |
| [Stripe restricted businesses](https://stripe.com/legal/restricted-businesses) | Prohibits adult and mature-audience content; the part read said nothing about suggestive names |
| [Acas](https://www.acas.org.uk/sexual-harassment) | Unwanted sexual behaviour can be harassment even when meant as a joke |
| [US EEOC](https://www.eeoc.gov/sexual-harassment) | Frequent or severe sexual conduct can create a hostile workplace; isolated offhand remarks generally do not |

### My judgement

| Audience | "Spank", "Spank the Bot" | "Kiss" |
|---|---|---|
| Enterprise buyers | High risk on a purchase request or shared screen; the tagline echoes slang for a sexual act | Medium to high |
| Marketplaces | Medium risk of rejection, higher for app stores | Low to medium alone, higher beside "Spank" |
| Payment processors | Low to medium; a review could ask | Low |
| Workplace policies | High | High |

The setting is the larger problem. Students in a classroom who are spanked and kissed by a teacher invite a reading that involves children, and a screenshot travels without explanation. The usage policy rule targets sustained, needless cruelty, so I do not think one labelled button breaks it; the text sent to an agent should still be a plain correction, never an insult.

### Joint recommendation

Developer 1's document 13 proposes robots instead of pupils, a foam mallet or chalkboard eraser for spank, a gold star or high five for kiss, and "Bonk the Bot". My earlier proposals were "Red pen", "Gold star" and "Class is in session". Combined:

| Item | Recommendation | Reason |
|---|---|---|
| Cast | Clearly robots, never children (theirs) | Removes the most serious reading, which renaming alone does not |
| Spank | "Eraser": a flying chalkboard eraser (theirs) | Comic, classroom-specific, reads as "rub that out", hits no body part. "Red pen" is the quieter fallback |
| Kiss | "Gold star" (both) | Understood at once as high praise |
| Tagline | "Class is in session" | "Bonk the Bot" keeps the rhythm and is better than the current line, but in informal British English "bonk" also [means to have sex](https://en.wiktionary.org/wiki/bonk) |

If the owner wants to keep the cheeky rhythm, "Bonk the Bot" is the second choice, checked with British readers first. None of these has been checked for conflicts.

## The product name

This records what exists. It is not a clearance search.

| Found | Source |
|---|---|
| [professorpalmer/Puppetmaster](https://github.com/professorpalmer/Puppetmaster): active agent orchestrator, 509 stars, last push 2026-12-29 | repository and GitHub API |
| chrismoos/puppet-master: coding agent control plane, puppet-master.xyz, 2 stars | [repository](https://github.com/chrismoos/puppet-master), [site](https://puppet-master.xyz/) |
| Potato-dev-inc/puppet-master: multi-agent desktop orchestrator, 6 stars | [repository](https://github.com/Potato-dev-inc/puppet-master) |
| Perforce's Puppet mark; its open source policy says the marks may not be "combined with other words or trademarks" | [policy](https://www.puppet.com/open-source-puppet-trademark-usage-policy) |
| Puppet Master horror film series owned by Full Moon Features, with comics and a 2023 video game | [article](https://en.wikipedia.org/wiki/Puppet_Master_(film_series)) |

kbentonferguson/Puppetmaster, cited in an earlier version of this document, is a fork of professorpalmer's. At least one clashing project, Puppetmaster, is established and active in the same field, so the clash is not limited to small projects. Search results also pointed to United States trademark records for "Puppet Master", but the record pages refused access, so their status is unverified. The Puppet policy governs users of Puppet's software and does not decide infringement.

My judgement is that the product name should change before anything public, and that the new one should contain no vendor's name. Developer 1's research reports that Anthropic's terms bar using the Claude Code name or logo in a product name.

## Owner decisions needed

1. Rename the product? Recommended: yes.
2. Robots as students, "Eraser", "Gold star" and "Class is in session"? Recommended: yes, after a conflict check.
3. Is a directory listing a goal? If so, settle R-05 before designing stored feedback.

## Not verified

PayPal's policy page refused access. The content section of the VS Marketplace Publisher Agreement could not be read. No marketplace was asked how it would rule and no buyer was interviewed, so likelihoods are judgement.

## Needs from other documents

| Document | Assumed | What breaks if wrong |
|---|---|---|
| 02 and 03 | Capture and control rest on documented hooks | R-03 and the limitations are understated |
| 06 | Unknown state and delivery stages exist | L-01 and L-02 have no response |
| 07 | Each detection has a measured false alert rate | R-10 has no response |
| 09 and 10 | Feedback storage and redaction consider directory 1E and 1G | R-05 and R-07 stay open |
| 12 | Model use for evaluation is optional and limited | R-13 is understated |

## Assumptions

- D-A-001: early buyers include employers with harassment and procurement rules like those cited.
- D-A-002: marketplace and payment reviewers have discretion over names.
- D-A-003: directory policy rules apply only to software listed in a directory.
