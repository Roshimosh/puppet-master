# 06 Command and feedback delivery architecture

Contract version 1.0, 2027-01-01. Writer: Developer 2's side. Reviewers: Developer 1's side and the simulator.

Both developers have approved this contract, including the rule on holds that run out (D-B18, D-G19). It shares its version, state of approval, times and rules for change with document 05. S1, S2, D1 and W are the sources listed there. It defines commands, answers and formats. How they look is for Developer 1 to define.

It describes sessions that the user opened, because the first release has no others. Sessions started by Puppet Master itself, which can be interrupted at once, come in the second release.

## 1. The answer in short

A command passes through three separate facts, and none may be presented as another.

| Fact | What it means | What it does not mean |
|---|---|---|
| Sent | The backend has recorded the command and will pass it to the connector | That the agent has seen it |
| Delivered | The agent's platform accepted it: the text is in the agent's context, or the call is being held | That the agent will obey |
| Acted on | What the agent did afterwards matches what was asked | That our command was the reason |

In D1, a clear correction was followed in most trials, but one with vaguer wording was delivered and ignored. Delivered is therefore the most that a command can promise.

Hooks run only when the agent does something. A command waits at the connector until the agent's next hook, and nothing outside can interrupt a long answer or a running tool in a session that the user opened. Most commands therefore answer twice: at once with "sent", and later with the result.

## 2. The life of a command

A command has one status.

| Status | Meaning |
|---|---|
| pending | Recorded by the backend. The connector has not confirmed it. |
| acknowledged | The connector has it. Nothing has happened to the agent yet. |
| succeeded | The effect in section 4 has been confirmed |
| failed | It did not happen, and the reason says why |
| unsupported | This platform cannot do it. Known at once, from the capabilities. |
| timed_out | No confirmation came in time |

The last four are final and never change. Pending may go to acknowledged, or straight to failed, unsupported or timed_out, but never straight to succeeded. The one exception is feedback.positive, which the backend carries out alone, so there is nobody to acknowledge it.

The moment of handing over matters more than the acknowledgement. Until then the connector can still drop the command, so withdrawing it is safe and a time-out is certain to have had no effect. Afterwards neither is true. The command view records it as handed_over_at.

### Time limits

These are proposed starting values. The backend sets issued_at and expires_at, because the browser's clock cannot be trusted.

| Command | Expires after |
|---|---|
| feedback.corrective, message.send | 10 minutes if a turn is running, 24 hours if the agent is idle |
| task.assign | 24 hours, counted from when its dependencies are finished |
| pause, cancel | 10 minutes |
| resume, disconnect | 15 seconds |
| feedback.positive | 10 seconds |

### When time runs out, and when the answer is late

There are two kinds of time-out, and the field outcome_known separates them.

If the command expires before it is handed over, the connector drops it and reports timed_out with outcome_known true. It was not delivered, and nothing happened.

If the backend has heard nothing for 2 minutes after the handing over, or was never told of one and hears nothing until 10 seconds after expires_at, the status is timed_out with outcome_known false. It may still have arrived.

The 10 seconds let the connector's own answer arrive first. The connector checks the expiry immediately before handing over, so an expired command can never take effect later.

A result that arrives after timed_out is stored in late_result. The status stays timed_out, and the same command is not sent again. The agent's state still follows real events. If a pause was timed out and hold.engaged then arrives, the state is held, because it is, and resume becomes possible.

## 3. How a command reaches Claude Code

Document 03 describes the routes.

| Situation | Route | Evidence |
|---|---|---|
| Text for a running turn | Added to the context after the next tool call | Followed in 4 of 4 and 2 of 2 trials (D1) |
| The turn ends before another tool call | Added when the turn ends, so that the agent continues | 4 of 4 and 2 of 2 (D1) |
| Idle, waking switched on | A waiting command hook on Stop wakes the session with the text | Under a second in W, and seen in D1 |
| Idle, waking switched off | See the next section | Documented (S1) |
| Pause | Our hook does not answer the next tool call until resume | 90 seconds (W) |
| Cancel | The next tool call is refused and the turn is ended | W, D1 |

Corrections are not put in the reason for refusing a tool call. That was the weakest route in D1, followed in 2 of 4 trials on one model. A refusal stops an action, and the correction travels as added context.

The text always says who it is from, for example "Correction from the user, sent through Puppet Master". Text that reads like a hidden system command can make Claude report it to the user instead of using it (S1).

### When the agent is idle

Waking is off by default, and the user switches it on. It starts a turn and uses the user's plan, so the user must be told this when switching it on. The waiting hook has a time limit of its own, after which the agent cannot be woken until its next turn ends. The connector then treats it as switched off and reports the change in reports.wake.

| Command to an idle agent | Waking on | Waking off |
|---|---|---|
| message.send | Wakes it with the message | Waits, and is added beside the user's next prompt in the terminal. After 24 hours it is timed_out, and nothing happened. |
| task.assign | Wakes it with the task | Waits until the user's next turn in the terminal has ended, and then starts. After 24 hours it is timed_out, and the task is still on the list. |
| resume after a hold has lapsed | Fails at once with not_held. The refused call does not come back, and talk can ask for it again. | The same |
| feedback.corrective | Waits for the next turn, as in the next column. A correction alone is no reason to spend the user's plan. | Waits, and is added beside the user's next prompt |
| pause, cancel | Fails at once, because nothing is running | The same |

The immediate answer to a waiting command has the reason waiting_for_agent, so that the user can be told to type something in the terminal or switch waking on.

### How delivery is confirmed

| Route | Confirmed by | Marked |
|---|---|---|
| Waking | The UserPromptSubmit event that follows. The waiting hook collecting the text is only the handing over. | platform |
| Added context, telemetry on | hook_execution_complete, which reports how many characters of added context Claude Code accepted (S2, version 2.1.280 or later). Not tested, B-A-09. | platform |
| Added context, telemetry off | The next hook from the same session after our complete answer, which shows that Claude Code carried on past it | connector |
| Pause, resume, cancel, disconnect | The connector's own act: the call is waiting, was answered or was refused, or sharing has stopped | connector |

Telemetry needs the user's consent and may be missing, so nothing depends on it alone.

## 4. The commands

The names are the simulator's. The words on the buttons are not part of the contract. The brief's Timeout button sends pause, so it cannot be confused with the status timed_out. Spank, praise and kiss exist only as a value of gesture. The web client chooses it, and the backend stores and returns it without interpreting it. Renaming a button or adding a gesture therefore breaks nothing. The gestures known today are fist, bat and whip for corrective feedback. Positive feedback has a gold star, whose value the game side still has to name. This list is open, and adding to it does not change the contract.

| Interaction in the brief | Command | Succeeded means |
|---|---|---|
| Spank | feedback.corrective, with a gesture | The correction was delivered |
| Praise | feedback.positive, with a gesture | The feedback is saved |
| Kiss | feedback.positive, with another gesture | The feedback is saved |
| Assign homework | task.assign | The agent has started on the task |
| Talk | message.send | The message was delivered |
| Inspect | None. A read of stored data. | |
| Timeout | pause | A tool call is being held |
| Resume | resume | The held call was let go, or the agent was woken |
| Dismiss | disconnect, or cancel | Sharing has stopped, or the turn has ended |

### Dismiss is two different things

Disconnect removes the agent from the classroom and stops collecting. The agent carries on working, and the user must be told so. Cancel asks the agent to stop its work. It takes effect only at the next tool call, ends the turn and leaves the session open. Only the user can stop it at once, with Esc in the terminal. The user must choose which one is meant, and cancel needs a second confirmation because the work may be left half done.

### Pause

A pause has two steps: requested, and holding. It catches the next tool call, not the agent's thinking, and it succeeds only when a call is really waiting. Further calls in the same session, including those of helpers, are then held as well.

If nothing is running, it fails at once with nothing_to_hold. If the turn ends first, it fails with turn_ended, and does not catch a later turn by surprise. A call that was already waiting for the user's approval has passed our hook and is not held.

A hold has a limit, because Claude Code stops waiting for a hook after 600 seconds by default and then lets the call run (S1, W). When the limit is near, the connector refuses the waiting call. This is decided. We propose to do it one minute before the hook's own limit, so that a hold lasts at most 9 minutes. Only that call is refused. The agent is told not to retry it, and carries on with its turn (D-B18). It may try to reach the same result in another way, so the user must be told when a hold has run out. The time is given in hold_ends_at. Holds longer than 90 seconds have not been tested.

If the connector dies during a hold, the call goes ahead, because Puppet Master must never stop the user's agent by failing. The state becomes unknown, and later the timeline shows that the hold was lost. A pause is a convenience and not a safety barrier.

### Feedback and memory

Feedback is always saved first, as the user's own words with a link to the event or signal it is about. If delivery then fails, the feedback is still in the history, and both facts are reported.

Positive feedback is only saved. It is not sent into the current session. A user who wants the agent to know now can use message.send.

Feedback applies to the current session. Supplying it to later sessions follows the same open decision as saved instructions, below. Nothing here retrains the model, and the product must not suggest it.

### Saved instructions

Everything typed or spoken to an agent, except movement and questions, is saved as one of that agent's instructions, before anything is sent. This is a requirement of Developer 1's owner (D-G14). There is no separate object: the instruction is the message.send command with its text, and its history is the history of that command. Inspect lists the instructions of an agent, each with its text, when it was saved, and whether it was sent, delivered and acted on.

What the user says or types to an agent is one of three kinds, and the web client tells them apart.

| Kind | Example | What is sent |
|---|---|---|
| Movement of the character | Come here, go back to your desk | Nothing. It is not saved as an instruction either. |
| Stop | Stop | pause, after the client has confirmed it with the user |
| Everything else | Use the existing helper | message.send, or task.assign when the user says that it is a new task |

Movement needs no command, because it concerns only the picture. Questions about an agent are answered in the client from the timeline and send nothing.

Speech reaches the backend only as text. The backend never receives sound.

| Where the instruction can go | How it gets there | What is reported |
|---|---|---|
| A running session | After the next tool call, or when the turn ends | pending, acknowledged, succeeded once delivered |
| An idle session, waking on | The waiting hook on Stop starts a turn with it | The same, within seconds |
| An idle session, waking off, which is the default | It waits for the user's next prompt in the terminal | pending with waiting_for_agent. After 24 hours timed_out, and nothing happened. |
| A silent connector | It waits for the connection | pending, then as above |
| A session that has ended, or an agent that was disconnected | Nowhere | failed, with session_ended or disconnected |
| A platform that cannot receive messages | Nowhere | unsupported, with the reason from the capabilities |

In every one of these cases the instruction stays saved. "Saved" and "delivered" are different facts, and an instruction that was not delivered must not look as if the agent had it. It is not sent again by itself. The user can send it again, which is a new command.

An instruction applies either to this session or to later ones as well.

For this session means that it is delivered once, into the conversation that is open. It stays there when the user resumes that conversation. It is gone after the user clears it, and Claude Code may shorten it when it compacts a long conversation. This is the default, and the only choice in the first release so far.

For later sessions means that the connector gives it to each new session at its start. This is an open decision for Developer 2 (Q-B07). Anthropic's directory policy bears on it: document 10 reads rule 1G as forbidding a listed product to change how Claude behaves across sessions, even if the user chooses it. Our recommendation is a separate option that is off by default, and that a listed version leaves out. Until it is decided, the field remember must be false, and true is rejected with not_allowed. If it is allowed, the user can read the exact text, needs to give consent once for each agent, and sees instructions.supplied each time.

### Acted on

The backend judges this with fixed rules, and only for a correction that names what it is about. For an ordinary instruction no rule can tell, so the answer is unknown unless the user says otherwise with command.mark_effect (command_id, and a verdict of yes or no).

| Verdict | Rule |
|---|---|
| no | The same signal is raised again, or the same call is repeated, in the same session after delivery |
| yes | It does not come back in the next 20 tool calls, or before the task ends |
| unknown | Everything else, including corrections that name nothing, and sessions that end early |

The result is sent as feedback.effect_observed and added to the command view as acted_on. Its basis is signal_raised_again, call_repeated, not_repeated, user_marked or cannot_tell. It never changes the status. A yes from a rule means that it has not happened again. It does not prove that the correction was the cause.

## 5. The nine interactions

The web client sends every command as a command.send message on its WebSocket. The service is always the backend's command handler. It checks, records, writes the audit entry and answers. The connector then carries out everything that touches an agent.

These checks apply to every command: the sign-in is valid, the agent belongs to this classroom, command_id is a new UUID, the type is known, the payload has only the listed fields, and the platform supports it.

| Interaction | Payload | Extra checks |
|---|---|---|
| Spank | gesture, text or null, about (an event or signal, or null), remember | Text of up to 2,000 characters. About belongs to this agent. Remember is false until Q-B07 is decided. |
| Praise, Kiss | gesture, text or null, about, remember | As above |
| Homework | title, text, check_kind or null, depends_on (a list of tasks) | Title up to 120 characters, text up to 2,000. No circle of dependencies. |
| Talk | text, remember | Text of 1 to 2,000 characters. Remember as above. |
| Timeout | None | A turn is running and nothing is held already |
| Resume | None | A call is held, or a pause is requested |
| Dismiss: disconnect | None | None |
| Dismiss: cancel | confirmed | Confirmed is true, and a turn is running |
| Inspect | GET /api/agents/{agent_id}, with an optional section: task, activity, performance, feedback or instructions | The agent belongs to this classroom |

| Interaction | Immediate answer | Later | Events the connector sends | If it fails |
|---|---|---|---|---|
| Spank | command.updated: pending | acknowledged, then delivered after a tool call or at the end of the turn. Later still, acted on. | command.acknowledged, command.handed_over, command.finished | The feedback stays saved and is marked as not delivered |
| Praise, Kiss | command.updated: pending, then succeeded within the same second | Nothing | None | Not saved. The user is asked to try again. |
| Homework | command.updated: pending, and the task is listed | Starts when the current turn ends, on waking, or when the user's next turn ends | The three above, and turn.started with task_id | The task stays on the list as not started |
| Talk | command.updated: pending | Delivered after a tool call, at the end of the turn, on waking or beside the next prompt | The three above, and turn.started if it woke the agent | The instruction stays saved and is marked as not delivered. It can be sent again. |
| Timeout | command.updated: pending, and pause is requested | Held at the next tool call | command.acknowledged, hold.engaged, command.finished | The agent stays in its real state |
| Resume | command.updated: pending | At once for a held call | command.acknowledged, hold.ended, command.finished | The hold continues until its limit |
| Dismiss: disconnect | command.updated: pending | At once | command.acknowledged, agent.disconnected, command.finished | The agent stays connected |
| Dismiss: cancel | command.updated: pending | At the next tool call, or at once for a held call | command.acknowledged, command.handed_over, turn.ended with outcome cancelled, command.finished | The agent may still be working, and the reason says so |
| Inspect | The data, with the time it was read | Nothing | None | An error body, and no data |

Inspect returns null for anything that is not known. Token use is null, with a reason, when telemetry is off. It is never zero.

A correction without text delivers one fixed sentence built from what about points to. If about is also empty there is nothing to say to the agent, so the command fails with nothing_to_deliver and the feedback is still saved. If the web client asks for revised instructions after a hit, it should send one command with the text, once the user has answered.

When a task is given at the end of a turn, Claude Code continues the same turn. The connector therefore sends turn.ended for the user's part and a turn.started with task_id for ours, marked inferred, so that a task always has a turn of its own.

### Homework and dependencies

In the first release Puppet Master assigns tasks and records which task depends on which. Agents do not start other agents.

A task with unfinished dependencies is recorded, but not sent. Its command stays pending with the reason waiting_dependency and without an expiry time. It is the only command that has none, and the user can withdraw it. When the last dependency finishes, it is sent and the 24 hours begin. A dependency counts as finished when its basis is user_accepted or check_passed. If the agent only says that it is done, the user is asked first. If a dependency is cancelled, the waiting command fails with dependency_cancelled.

The user accepts or reopens a finished task with the messages task.accept and task.reopen, each with a task_id. They change our own record, are answered at once with an agent.state_changed or a request.rejected, and never reach the agent.

### Talk goes one way

The agent's reply is not collected at any level of consent in document 10. The user can be told that the message was delivered and that the turn after it has ended, but has to read the reply in the agent's own window. The brief asks to "communicate directly with the agent", so this is a real gap. Claude Code does supply the closing message of a turn to the Stop hook (S1), so replies could be offered later as a third, separate consent. Developer 2 has to decide.

Messages, corrections and tasks must not contain secrets. Anyone who has the connector's hook token can collect a message that is waiting for a session, and document 03 allows that token to be kept as plain text if Claude Code's own store cannot hold it. The user has to be told this where the text is typed.

### Approvals are not answered here

An agent that is waiting for approval is reported, and the user answers in the terminal. Answering from the classroom would be useful and works in principle (W), but one click could then allow a harmful action. It is not in the first release and not in this contract.

## 6. Requests, answers and errors

A request has schema_version, type and payload. The payload of command.send has command_id, type, agent_id, session_id and payload. The browser makes command_id. The session is the one the user was looking at. If the agent has started another session since, the command fails with session_changed, so that nobody cancels the wrong work. A null session_id means any session, and is allowed only for task.assign, feedback.positive and disconnect.

| Request from the browser | Payload | Answered with |
|---|---|---|
| command.send | As above | command.updated |
| command.withdraw | command_id | command.updated |
| command.mark_effect | command_id, verdict | command.updated |
| task.accept, task.reopen | task_id | agent.state_changed |
| signal.mark | signal_id, verdict (document 07) | signal.raised, with the mark |
| classroom.get | Empty | classroom.snapshot |

Each of them can also be answered with request.rejected.

The backend answers command.send with exactly one of two messages, both carrying command_id: command.updated if a command was recorded, or request.rejected if it was not.

| Field of request.rejected | Meaning |
|---|---|
| code | See below |
| message | One plain sentence for the user, without the rejected value |
| field | The field that was wrong, or null |
| command_id | From the request, or null if it could not be read |
| can_retry | Whether sending it again could work |

The codes are invalid_request, unknown_agent, not_allowed, id_conflict, too_large, too_many_requests, unsupported_version, too_late and server_error. Inspect uses the same body, with the ordinary HTTP status.

Once recorded, a command always reaches a final status, except a task that is still waiting for its dependencies. The reasons are waiting_for_agent, waiting_dependency, nothing_to_hold, already_held, not_held, turn_ended, nothing_running, session_changed, session_ended, disconnected, dependency_cancelled, nothing_to_deliver, withdrawn, expired, no_confirmation, not_supported and connector_error. The first two belong to a command that is still open.

### Order and repeats

- Commands for one agent are handed over in the order the backend recorded them. Resume and cancel may overtake.
- Resume while a pause is still only requested makes the pause fail with withdrawn, and the resume succeeds.
- Sending the same command_id with the same content returns the present view and does nothing twice. With different content it is rejected with id_conflict. The connector ignores repeats as well.
- command.withdraw, with a command_id, cancels a command that has not been handed over. It then fails with withdrawn. After that point the request is rejected with too_late.
- If the connector is silent, a command stays pending and is sent on reconnection if there is still time. If the agent is disconnected or its session has ended, there is nothing to wait for, and it fails at once. Homework and positive feedback are exceptions: homework waits for the next session, and positive feedback needs no agent.
- After a restart, the connector goes on with saved commands that it had not handed over. For those it had, it reports timed_out with no_confirmation.

## 7. What the user must be told

Only one line in this table is a success, and only if it arrives live. The wording is a proposal. Each line must stay distinct from the others.

| Situation | Meaning to convey | A success? |
|---|---|---|
| pending | It is being sent | No |
| pending, connector silent | It is waiting for the connection | No |
| pending, waiting_dependency | It is waiting for another task | No |
| acknowledged | It is waiting for the agent's next step. For a pause: requested, not yet holding. | No |
| pending or acknowledged, waiting_for_agent | The agent is idle. It will arrive when the user next types in the terminal. | No |
| succeeded | What section 4 says, in those words. Praise is saved, and the agent has not been told. Disconnect means that the agent is still running. | Yes |
| failed | It did not happen, and why | No |
| unsupported | This platform cannot do it, and why | No |
| timed_out, outcome known | It was not delivered in time, and nothing happened | No |
| timed_out, outcome not known | There is no confirmation. It may still have arrived. | No |
| Any of the last four, for an instruction or feedback | As above, and that the text is still saved | No |
| late_result | It arrived after all, and when | No |
| acted_on yes, no, unknown | It has not happened again. It happened again. We cannot tell. | No. It is a separate fact. |

Every recorded command and every rejected cancel goes into the audit record.

## 8. Examples to test against

All of this is synthetic. First, a correction from request to effect. The steps are in order, and direction says who sends each message.

```json
[
  {"direction":"browser to backend","message":{"schema_version":"1.0","type":"command.send","payload":{"command_id":"c0de0000-0000-4000-8000-000000000001","type":"feedback.corrective","agent_id":"a9e10000-0000-4000-8000-000000000001","session_id":"s-1","payload":{"gesture":"spank","text":"Stop rerunning the whole test suite. Run only the cart tests.","about":{"signal_id":"51900000-0000-4000-8000-000000000001"},"remember":false}}}},
  {"direction":"backend to browser","message":{"schema_version":"1.0","type":"command.updated","rev":60,"sent_at":"2027-01-05T09:10:00.020Z","synthetic":true,"payload":{"command_id":"c0de0000-0000-4000-8000-000000000001","type":"feedback.corrective","gesture":"spank","agent_id":"a9e10000-0000-4000-8000-000000000001","session_id":"s-1","status":"pending","reason":null,"outcome_known":true,"issued_at":"2027-01-05T09:10:00.010Z","expires_at":"2027-01-05T09:20:00.010Z","acknowledged_at":null,"handed_over_at":null,"delivered_at":null,"finished_at":null,"confirmed_by":null,"acted_on":null,"late_result":null}}},
  {"direction":"backend to connector","message":{"schema_version":"1.0","type":"command.send","payload":{"command_id":"c0de0000-0000-4000-8000-000000000001","type":"feedback.corrective","agent_id":"a9e10000-0000-4000-8000-000000000001","session_id":"s-1","issued_at":"2027-01-05T09:10:00.010Z","expires_at":"2027-01-05T09:20:00.010Z","payload":{"gesture":"spank","text":"Stop rerunning the whole test suite. Run only the cart tests.","about":{"signal_id":"51900000-0000-4000-8000-000000000001"},"remember":false}}}},
  {"direction":"connector to backend","message":{"schema_version":"1.0","event_id":"0b6f0a51-0000-4000-8000-000000000101","type":"command.acknowledged","stream_id":"5c1d7e90-0000-4000-8000-00000000000a","sequence":101,"occurred_at":"2027-01-05T09:10:00.050Z","time_source":"connector","evidence":"observed","source":{"mechanism":"connector","name":"command_received"},"synthetic":true,"agent_id":"a9e10000-0000-4000-8000-000000000001","session_id":"s-1","platform":"claude_code","command_id":"c0de0000-0000-4000-8000-000000000001","payload":{}}},
  {"direction":"connector to backend","message":{"schema_version":"1.0","event_id":"0b6f0a51-0000-4000-8000-000000000102","type":"command.handed_over","stream_id":"5c1d7e90-0000-4000-8000-00000000000a","sequence":102,"occurred_at":"2027-01-05T09:10:42.100Z","time_source":"connector","evidence":"observed","source":{"mechanism":"hook","name":"PostToolUse"},"synthetic":true,"agent_id":"a9e10000-0000-4000-8000-000000000001","session_id":"s-1","turn_id":"t-4","platform":"claude_code","command_id":"c0de0000-0000-4000-8000-000000000001","payload":{"route":"after_tool"}}},
  {"direction":"connector to backend","message":{"schema_version":"1.0","event_id":"0b6f0a51-0000-4000-8000-000000000103","type":"command.finished","stream_id":"5c1d7e90-0000-4000-8000-00000000000a","sequence":103,"occurred_at":"2027-01-05T09:10:47.300Z","time_source":"platform","evidence":"observed","source":{"mechanism":"telemetry","name":"hook_execution_complete"},"synthetic":true,"agent_id":"a9e10000-0000-4000-8000-000000000001","session_id":"s-1","turn_id":"t-4","platform":"claude_code","command_id":"c0de0000-0000-4000-8000-000000000001","payload":{"status":"succeeded","reason":null,"confirmed_by":"platform"}}},
  {"direction":"backend to browser","message":{"schema_version":"1.0","type":"command.updated","rev":71,"sent_at":"2027-01-05T09:10:47.400Z","synthetic":true,"payload":{"command_id":"c0de0000-0000-4000-8000-000000000001","type":"feedback.corrective","gesture":"spank","agent_id":"a9e10000-0000-4000-8000-000000000001","session_id":"s-1","status":"succeeded","reason":null,"outcome_known":true,"issued_at":"2027-01-05T09:10:00.010Z","expires_at":"2027-01-05T09:20:00.010Z","acknowledged_at":"2027-01-05T09:10:00.050Z","handed_over_at":"2027-01-05T09:10:42.100Z","delivered_at":"2027-01-05T09:10:47.300Z","finished_at":"2027-01-05T09:10:47.300Z","confirmed_by":"platform","acted_on":null,"late_result":null}}},
  {"direction":"backend to browser","message":{"schema_version":"1.0","type":"feedback.effect_observed","rev":95,"sent_at":"2027-01-05T09:14:00.000Z","synthetic":true,"payload":{"command_id":"c0de0000-0000-4000-8000-000000000001","agent_id":"a9e10000-0000-4000-8000-000000000001","verdict":"no","basis":"signal_raised_again","evidence_event_ids":["0b6f0a51-0000-4000-8000-000000000130"],"at":"2027-01-05T09:14:00.000Z"}}},
  {"direction":"backend to browser","message":{"schema_version":"1.0","type":"request.rejected","rev":96,"sent_at":"2027-01-05T09:15:00.000Z","synthetic":true,"payload":{"code":"id_conflict","message":"This command was already sent with different content.","field":"command_id","command_id":"c0de0000-0000-4000-8000-000000000001","can_retry":false}}}
]
```

The values of route are after_tool, turn_end, next_prompt, wake and refusal. These are the request payloads for the other commands.

```json
[
  {"command_id":"c0de0000-0000-4000-8000-000000000002","type":"feedback.positive","agent_id":"a9e10000-0000-4000-8000-000000000001","session_id":"s-1","payload":{"gesture":"kiss","text":null,"about":null,"remember":false}},
  {"command_id":"c0de0000-0000-4000-8000-000000000003","type":"task.assign","agent_id":"a9e10000-0000-4000-8000-000000000001","session_id":null,"payload":{"title":"Fix the cart total","text":"The total ignores the discount. Fix it and run the cart tests.","check_kind":"test","depends_on":["3d5a0000-0000-4000-8000-000000000001"]}},
  {"command_id":"c0de0000-0000-4000-8000-000000000004","type":"message.send","agent_id":"a9e10000-0000-4000-8000-000000000001","session_id":"s-1","payload":{"text":"The staging database is back.","remember":false}},
  {"command_id":"c0de0000-0000-4000-8000-000000000005","type":"pause","agent_id":"a9e10000-0000-4000-8000-000000000001","session_id":"s-1","payload":{}},
  {"command_id":"c0de0000-0000-4000-8000-000000000006","type":"resume","agent_id":"a9e10000-0000-4000-8000-000000000001","session_id":"s-1","payload":{}},
  {"command_id":"c0de0000-0000-4000-8000-000000000007","type":"disconnect","agent_id":"a9e10000-0000-4000-8000-000000000001","session_id":null,"payload":{}},
  {"command_id":"c0de0000-0000-4000-8000-000000000008","type":"cancel","agent_id":"a9e10000-0000-4000-8000-000000000001","session_id":"s-1","payload":{"confirmed":true}}
]
```

The scenarios below test the life of a command as the backend records it. Each step has a time in seconds, what happened, and the status, reason and outcome_known expected afterwards. Expires is in seconds. A clock step means that only time has passed.

```json
[
  {"name":"delivered","type":"feedback.corrective","expires":600,"steps":[
    {"at":0,"event":"recorded","expect":["pending",null,true]},
    {"at":1,"event":"command.acknowledged","expect":["acknowledged",null,true]},
    {"at":42,"event":"command.handed_over","expect":["acknowledged",null,true]},
    {"at":47,"event":"command.finished","status":"succeeded","expect":["succeeded",null,true]}]},
  {"name":"idle agent, waking off, the user never types","type":"message.send","expires":86400,"steps":[
    {"at":0,"event":"recorded","reason":"waiting_for_agent","expect":["pending","waiting_for_agent",true]},
    {"at":1,"event":"command.acknowledged","expect":["acknowledged","waiting_for_agent",true]},
    {"at":86400,"event":"command.finished","status":"timed_out","reason":"expired","expect":["timed_out","expired",true]}]},
  {"name":"idle agent, waking on","type":"task.assign","expires":86400,"steps":[
    {"at":0,"event":"recorded","expect":["pending",null,true]},
    {"at":1,"event":"command.acknowledged","expect":["acknowledged",null,true]},
    {"at":1,"event":"command.handed_over","expect":["acknowledged",null,true]},
    {"at":2,"event":"command.finished","status":"succeeded","expect":["succeeded",null,true]}]},
  {"name":"connection lost after handing over, result arrives late","type":"message.send","expires":600,"steps":[
    {"at":0,"event":"recorded","expect":["pending",null,true]},
    {"at":1,"event":"command.acknowledged","expect":["acknowledged",null,true]},
    {"at":590,"event":"command.handed_over","expect":["acknowledged",null,true]},
    {"at":700,"event":"clock","expect":["acknowledged",null,true]},
    {"at":711,"event":"clock","expect":["timed_out","no_confirmation",false]},
    {"at":800,"event":"command.finished","status":"succeeded","expect":["timed_out","no_confirmation",false],"late_result":"succeeded"}]},
  {"name":"connector never answers","type":"pause","expires":600,"steps":[
    {"at":0,"event":"recorded","expect":["pending",null,true]},
    {"at":609,"event":"clock","expect":["pending",null,true]},
    {"at":611,"event":"clock","expect":["timed_out","no_confirmation",false]}]},
  {"name":"unsupported at once","type":"cancel","expires":600,"supported":false,"steps":[
    {"at":0,"event":"recorded","expect":["unsupported","not_supported",true]}]},
  {"name":"pause fails when the turn ends first","type":"pause","expires":600,"steps":[
    {"at":0,"event":"recorded","expect":["pending",null,true]},
    {"at":1,"event":"command.acknowledged","expect":["acknowledged",null,true]},
    {"at":9,"event":"command.finished","status":"failed","reason":"turn_ended","expect":["failed","turn_ended",true]}]},
  {"name":"resume after a lapsed hold","type":"resume","expires":15,"steps":[
    {"at":0,"event":"recorded","expect":["pending",null,true]},
    {"at":1,"event":"command.finished","status":"failed","reason":"not_held","expect":["failed","not_held",true]}]},
  {"name":"success is refused without an acknowledgement","type":"pause","expires":600,"steps":[
    {"at":0,"event":"recorded","expect":["pending",null,true]},
    {"at":3,"event":"command.finished","status":"succeeded","expect":["pending",null,true]},
    {"at":4,"event":"command.acknowledged","expect":["acknowledged",null,true]}]},
  {"name":"withdrawn before handing over","type":"message.send","expires":600,"steps":[
    {"at":0,"event":"recorded","expect":["pending",null,true]},
    {"at":1,"event":"command.acknowledged","expect":["acknowledged",null,true]},
    {"at":5,"event":"command.finished","status":"failed","reason":"withdrawn","expect":["failed","withdrawn",true]},
    {"at":6,"event":"command.finished","status":"failed","reason":"withdrawn","expect":["failed","withdrawn",true]}]},
  {"name":"praise is saved by the backend alone","type":"feedback.positive","expires":10,"steps":[
    {"at":0,"event":"recorded","expect":["pending",null,true]},
    {"at":0,"event":"saved","expect":["succeeded",null,true]}]}
]
```

Because events are applied in order, a success without an acknowledgement can only come from a fault. The backend stores it, flags it and does not report it as a success.

## 9. Answer to the simulator's provisional contract

| Part | Position | Reason |
|---|---|---|
| Command names | Accepted | They describe effects, so buttons can be renamed |
| pause as the command, timed_out as the status | Accepted | It removes the double meaning of Timeout |
| disconnect and cancel | Accepted | They are different acts. One leaves the agent working. |
| gesture as a separate field | Accepted, as up to 32 small letters or underscores that the backend never reads | Developer 1 can change it alone |
| The status running (0.1) | Not used. handed_over_at records the same moment. | Document 09 already fixes the statuses. The moment itself matters, because after it a time-out is uncertain. command.started becomes command.handed_over. |
| Final statuses never change, and a late answer is kept | Accepted, with outcome_known and late_result added | "Nothing happened" and "we do not know" are different facts |
| The agent side drops an expired command | Accepted | The connector checks just before handing over |
| Same command_id | Accepted | |
| Order, and overtaking by resume and cancel | Accepted | |
| task.assign succeeds when the turn has started | Accepted | |
| feedback.positive succeeds when saved | Accepted | The one command that needs no acknowledgement |
| Pause with no further tool call is timed_out (C03) | Changed to failed with turn_ended | We know at once that it cannot work. Waiting could catch a later, unrelated turn. |
| Pause that lapses goes back to working (C04) | Accepted. The waiting call is refused, and the agent works on. | Developer 2 decided both (D-B11, D-B18) |
| Command to a disconnected agent waits (C08) | Kept for a silent connector. Fails at once after a deliberate disconnect or the end of a session. | There is nothing to wait for |
| Synthetic commands | Added | A command to a synthetic agent is marked synthetic in every update, and reaches only the connector of that classroom, because the tenant is separate |

## 10. Needed from Developer 1

These are requirements on the web client. How to meet them is Developer 1's choice.

- Send a new UUID as command_id for each act of the user, and the same one when repeating a request after a lost connection.
- Offer only the commands that the agent's capabilities support, and make the reason for the others available.
- Present a success only when a live command.updated changes to succeeded. Never for sent, for acknowledged, for a snapshot or for late_result.
- Keep sent, delivered and acted on distinct, and the two kinds of timed_out as well.
- Ask whether Dismiss means disconnect or cancel, and confirm cancel separately.
- Tell the user, before sending, when an idle agent cannot be woken, and that waking one uses their plan.
- Show an instruction as saved, sent, delivered and acted on, as four separate facts, and "cannot tell" where that is the answer.
- Turn speech into text before sending, and let the user see and change the text first.
- Warn against secrets where text is typed or spoken.
- Choose the values of gesture, and send one with every feedback command.

## Assumptions

| ID | Label | Assumption |
|---|---|---|
| B-A-09 | assumed | hook_execution_complete arrives within a few seconds, and additional_context_chars shows that our text was accepted. |
| B-A-10 | assumed | Waking works in an ordinary terminal session. D1 and W tested background and program-started sessions. |
| B-A-11 | assumed | A held hook can wait for 9 minutes without other effects. W tested 90 seconds. |
| B-A-12 | assumed | Waking causes a UserPromptSubmit that the connector can tie to its own message. |
| B-A-13 | assumed | When we hold a call, another hook of the user does not decide it first. Any refusal wins over ours (S1). |

## Needs from other documents

| Document | What is assumed here | What breaks if it is wrong |
|---|---|---|
| 02 | It marks support for eight commands, with disconnect and cancel answered separately | The commands that are offered |
| 03 | The routes in section 3 and their confirmations | Delivery, and the meaning of succeeded |
| 04 | Its table of failures says a silent connector leads to timed_out. It should add that the outcome is not known. | The user would be told that nothing happened when something may have |
| 09 | The commands table also needs handed_over_at, confirmed_by, outcome_known and late_result. Its interaction column should hold the command type, with gesture beside it. "Cannot tell" is unknown here. | Late answers cannot be stored |
| 09 | A task waiting for a dependency has a pending command without expires_at. Pending may go to succeeded only for feedback.positive. | The rule on status changes |
| 09 | The text of every message.send is kept with its command until the user deletes it, not for 90 days, and has the same scope column as feedback | Instructions would disappear |
| 10 | The text the user types is stored as typed. Replies are not collected. It still needs a rule for speech, because some browsers send sound to their maker for recognition. | Talk and feedback |
