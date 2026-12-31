# SPIKE: controlling Claude Code sessions on Windows

This is a throwaway test, not product code. It checks what a local connector can do to real Claude Code sessions, on the points that Developer 1's macOS spikes listed as not tested. It ran on Windows 11 on 1 January 2027 (local time) with Claude Code 2.1.337 and the Haiku model.

Repeat everything with one command from this folder:

    node run.mjs

It needs Node and a signed-in Claude Code. It takes several minutes, starts six short sessions and uses the plan's limit. Add letters to run only some scenarios, for example `node run.mjs a c`. A repeat overwrites the files in evidence/. Scenario d creates one background session, stops it and removes it. The background service that Claude Code starts for it may keep running for a while.

The two settings files are passed on the command line, and user, project and local settings are not loaded, so your own settings are neither used nor changed. Claude Code still saves its normal transcripts of these sessions in its own folder. Every shell command outside a short harmless list is denied by the hook.

| Scenario | What it shows | Result |
|---|---|---|
| a | One session with an open input, the way the Agent SDK drives Claude Code: events, a denied call with a correction, a 90 second hold, a parked session woken from outside, a message during a tool call, an interrupt during a call and during a hold, a permission request answered from outside, ending a turn, and token use | 15 of 15 checks passed |
| b | The connector is not running | 1 of 1 passed. The agent worked normally. |
| c | The process is killed, then resumed; the effect of an open waiter | 3 of 3 passed |
| d | A background session held, released, woken and stopped | 2 of 3 passed. See below. |
| e | A hold that nobody releases | 2 of 2 passed |

The one failure is real and is left in the evidence. After `claude stop`, the documentation says the listing should read stopped. It still read done about two seconds later. The SessionEnd event did arrive, so use that event as the confirmation.

Scenarios a and c were run twice, because their first runs each had a failing check. In the first run of a, the session was still alive 15 seconds after its input was closed. The first run of c showed why: a Stop hook that waits in the background keeps a `claude -p` run open and holds back its result. The check in that run was also written wrongly, so it reported a failure. The script now closes the waiter first in a, and tests the effect directly in c. The saved evidence for a and c is from the second runs. Nine sessions were started in all, one more than planned.

The files in evidence/ hold named fields only. Raw hook payloads are never written. Paths, addresses and identifiers are redacted before saving. The stand-in connector listens on 127.0.0.1 with a new token for each run. Scenario d accepts requests without the token, because a background session may not receive it, and the telemetry address does the same there, so do not copy that part.

Each result comes from one or two runs. They show that a mechanism works, not how often a model obeys.
