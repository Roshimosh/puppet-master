# 07 Behavioural intelligence

Version 0.3-draft, 2027-01-01. Lead: Developer 2.

## The answer in short

Of the ten detections in the brief, six are best done with fixed rules, three with simple statistics on the agent's own history, and one, resource use, with both. No machine learning model is proposed for the first release, because nothing exists to test one against: there are no examples marked as right or wrong. Everything here runs on Python's standard library.

Baselines still do what the brief asks for. They learn what is normal for one agent from its own past, and they can explain every alarm in one sentence.

Two detections are weaker than their names suggest. Task deviation can prove that a rule was broken, but not that an agent has lost sight of its goal. Conflicting outputs can prove that two agents work against each other on the same file, but not that their answers disagree. The reason is privacy: document 10 does not collect prompts, replies, file contents or command output. We agree with that choice, and the product should not claim more.

## What a signal is

A detection raises a signal, as defined in document 05. A signal never changes the state of an agent and never sends a command. The user decides what to do.

| Field | Type | Meaning |
|---|---|---|
| signal_id | UUID | |
| kind | string | One of the ten below |
| status | string | open or cleared |
| agent_id | UUID | |
| other_agent_id | UUID or null | For the two kinds that concern a pair |
| session_id, task_id | string or null | |
| method | string | rule or statistic |
| rule_id, rule_version | string | Which rule fired, so that it can be tested again |
| severity | string | info, warning or serious, from the table below and nowhere else |
| summary | string | One sentence that says what was counted. It is built from a fixed pattern. |
| facts | object | The numbers behind the sentence |
| evidence_event_ids | array | At least one event. Without evidence the signal is invalid. |
| possibly_incomplete | boolean | Some events were lost, so a count may be too low |
| raised_at, updated_at | UTC time | |
| cleared_at, cleared_reason | UTC time and string, or null | stopped, session_ended, marked_wrong or expired |
| mark | string or null | The user's answer: correct or wrong |

One signal stays open while the behaviour goes on, and its counts are updated. The same rule does not raise a second one for the same thing.

| Severity | Given to |
|---|---|
| serious | A profile rule was broken. Two agents have changed the same file and a check then failed. A limit set by the user has been passed. |
| warning | A loop, repeated failures, two agents changing the same file, resource use or time far above normal, degradation |
| info | Unnecessary operations, duplicate work, positive deviations |

Severity comes only from this table. No model, statistic or text can raise it.

## The ten detections

The numbers are proposed starting values. They have not been tested on real agents, and they belong in one settings file.

### 1. Task deviation (task_deviation)

Method: rules. The connector compares each tool call with the agent's profile: a tool that is not permitted, a file outside the project or in a forbidden folder, or an effect such as publishing that the profile rules out. It sends only the identifier of the rule (rule_hits) or the marks outside and effects. One match is enough.

Why not simpler, and why not more: this is the simplest method. A language model could give an opinion on whether the work still serves the goal, but it would need the prompt and the contents, which we do not collect, and its answer could not be checked.

Warm-up: none, but it needs a profile. With an empty profile, this detection is off and says so.

How it fails: an agent can stray while using only permitted tools, and nothing is raised. A command can reach a forbidden folder in a way the connector does not recognise. A profile that is too strict raises signals for normal work.

### 2. Repetitive tool usage (repetitive_tool_use)

Method: rule. The same input_digest with the same result_digest at least 4 times in the last 20 calls of a turn, with no changed file in between. A group of two or three calls that repeats 4 times counts as well.

Why not simpler: counting calls to the same tool would accuse every agent that reads many files. The equal result and the unchanged files are what make it a loop.

Warm-up: none.

How it fails: waiting for something by asking again and again looks like a loop when the answer does not change, for example "still building". A loop with small changes in its input is missed. If a platform gives no result, the rule needs 6 equal inputs instead and says that results were not compared.

### 3. Unnecessary operations (unnecessary_operations)

Method: rule. The same file read at least 3 times with the same result in one session, or a check run again after it passed, with no file changed in between. A context compaction resets the count, because the agent has lost what it read.

Why not simpler: any fixed limit on the number of calls would punish large tasks.

Warm-up: none.

How it fails: "unnecessary" is a judgement, and careful agents read things twice. It is therefore always info. Files changed by a command may not be reported, so a needed second read can be counted. We cannot see work that was pointless for other reasons.

### 4. Abnormal token and resource use (abnormal_resource_use)

Method: a rule for a limit that the user sets for each turn or task, and a statistic for the rest. The statistic compares the tokens of a finished turn with the agent's own history, as described under Baselines.

Why not simpler: one limit for everybody cannot fit both small and large tasks. The user's limit is still the more reliable half, and works from the first turn.

Warm-up: none for the limit, 30 turns with the same model for the statistic.

How it fails: token use is missing when telemetry is off. The detection is then unavailable and says so, and never treats missing as zero. A larger task is not a fault, so a justified large task raises it too. Memory and processor use are not measured at all.

### 5. Execution time anomalies (execution_time_anomaly)

Method: statistic. The time of a tool call is compared with the agent's own history for the same kind of call, for example test runs. It is raised while the call is still running, as soon as the limit is passed.

Why not simpler: 5 minutes is long for reading a file and normal for a build. One fixed limit would be wrong for nearly everything.

Warm-up: 30 calls of the same kind. Until then, only the tool's own time limit is used.

How it fails: a slow computer or network slows every agent at once. If at least two agents on one connector are slow together, the summary says that the computer may be the cause. Time spent waiting for approval or held is taken out, but only as well as we know when the approval came.

### 6. Repeated failures (repeated_failures)

Method: rule. The same input has failed 3 times with no changed file in between, or 5 calls in a row have failed, or 3 turns in a row have ended as failed. Calls refused by the user, the platform or us are not failures.

Why not simpler: one failure is normal work. Tests are supposed to fail while an agent is fixing them, which is why a changed file resets the first count.

Warm-up: none.

How it fails: some commands report failure as an ordinary answer, such as a search that finds nothing. An agent that hides failures inside a successful command is missed.

### 7. Conflicting outputs (conflicting_outputs)

Method: rule. Two agents in the same project change the same file within 30 minutes. It becomes serious if a check that had passed after the first change fails after the second.

Why not simpler: being in the same project is normal and says nothing. Comparing the meaning of two answers would need their contents.

Warm-up: none, but both agents must be connected and in the same project.

How it fails: two agents can share a file in good order, one after the other, and that raises a warning. Two agents that make opposite decisions in different files are missed. Changes made by commands are reported only in part. Separate working copies of one repository count as separate projects, so their conflicts are seen only when merging.

### 8. Duplicate work (duplicate_work)

Method: rule. Two open tasks with the same text, compared by the backend, or two agents in the same project that make at least 5 equal calls with effects on files or checks within 2 hours. Common calls, such as asking for the status of the repository, are left out: a call counts only if fewer than 10 in 100 of the project's turns contain it.

Why not simpler: two agents always share some calls. Why not more: comparing the meaning of tasks would find reworded duplicates, but a wrong guess costs the user more than a missed one.

Warm-up: none for tasks. 30 turns in the project for the list of common calls.

How it fails: the same work done in two different ways is missed. Deliberate double work, such as two agents trying the same fix, is reported although it is wanted. Fingerprints use a key for each installation, so agents on two computers cannot be compared.

### 9. Performance degradation (performance_degradation)

Method: statistic. The last 20 finished turns are compared with the 40 before them, once every 20 turns, on three measures: tokens for each turn, time for each turn, and the share of failed tool calls. For the first two, it is raised if the recent median is above the upper quarter of the earlier turns and at least 1.5 times their median. For the third, if the share has doubled and risen by at least 10 percentage points.

Why not simpler: comparing two single turns shows only that tasks differ.

Warm-up: 60 turns with the same model.

How it fails: harder tasks look like a worse agent. This cannot be solved with the data we have, so the summary says "uses more than before" and never "has become worse". A change of model starts the history again and is reported as the likely cause.

### 10. Positive performance deviations (positive_deviation)

Method: statistic with a condition. A task counts only if its basis is user_accepted or check_passed, and nothing reopened it. It is raised when the last 5 such tasks all needed fewer tokens or less time than the lower quarter of the agent's earlier ones.

Why not simpler: a fast turn alone may mean that the agent gave up. Without a verified result, speed is not a virtue.

Warm-up: 20 verified tasks. Many users will not see this for weeks.

How it fails: easy tasks look like good work. An agent that weakens a test to pass it could be rewarded. If a file recognised as a test was changed during the task, only user_accepted counts.

## Baselines

A baseline belongs to one agent, one model and one measure, for example tokens for each turn. It uses the logarithm of the last 200 values from the last 30 days, and keeps the median and the median distance from it (MAD). A value is abnormal if it is above the median by more than 3.5 times the MAD, scaled by 1.4826, and also at least 3 times as large as the median. The second condition stops alarms about tiny differences in very regular work.

We chose the median because a few extreme turns hardly move it, while a mean and standard deviation are spoiled by exactly the turns we want to find. The standard library's statistics module has what is needed.

A small simulation supports the choice. It is synthetic: 20,000 made-up histories for each shape, none containing a real anomaly, so every alarm is false. The shapes are our guess, and real agents may differ.

| Shape of the made-up data | History of 10 | History of 30 | History of 100 | Mean plus 3 standard deviations, history of 30 |
|---|---|---|---|---|
| Log-normal | 1.3% | 0.3% | 0.1% | 3.4% |
| The same, with 5% from a group 4 times slower | 1.9% | 0.5% | 0.2% | 3.4% |
| Heavy tail | 2.8% | 1.9% | 1.6% | 3.4% |

This is why the warm-up is 30 and not 10. With 100 turns a day, the last shape would still give about two false alarms a day, which is about as many as people will tolerate.

The rule for degradation was tested in the same way, on 5,000 histories for each shape. It raised a false alarm in 1.4% to 2.6% of comparisons, and found a real doubling in 67% to 82%. It will miss some real changes, and we prefer that to crying wolf.

During warm-up the agent's record says how many turns are still needed. Synthetic data never enters a real baseline, because it belongs to a separate tenant (document 05). Turns with possibly_incomplete are left out.

## When rules run

Rules run in the backend as events are applied, in the order of sequence. The profile rules of detection 1 run in the connector, because only it sees the full input. Statistics run when a tool call or turn ends, and detection 5 also on a clock. Events that arrive late after a lost connection are evaluated as well, but a signal whose behaviour is already over is stored as cleared and not raised as new.

If a detection cannot work, because telemetry is off, the profile is empty or the platform does not report results, the agent's record says so. Silence must not look like good behaviour.

## Learning from the user

Every signal can be marked correct or wrong. For each kind we then know the share of wrong signals among those marked. This is the only honest measure of quality we have, and it says nothing about what was missed.

When 5 of the last 10 marked signals of one kind for one agent are wrong, the product offers to switch that kind off for that agent. It does not do so by itself, and never offers it for broken profile rules.

Before release, every rule needs recorded examples: at least one case where it must fire, one where it must not, and one just below its limit. The simulator's scenarios are suitable. Their labels must stay outside the backend.

## Where machine learning would earn a place

A trained model cannot be evaluated today. We would need marked signals, and in the first release there is one local user. scikit-learn becomes worth adding for one kind of signal when all of these are true:

- there are at least 200 marks of that kind, with at least 50 of each answer, from more than one user who agreed to this use
- the model is tested on later data than it was trained on
- it gives fewer wrong signals than the rule while finding at least as many correct ones
- it can still name the facts behind each signal

With 50 examples, a measured share can still be off by about 14 percentage points in either direction, so fewer would show nothing. The most likely first candidate is repeated failures, where many small facts could be combined. Unsupervised methods, such as isolation forests, do not avoid the problem. They always find something unusual, and nobody could say whether it matters.

A language model may later add an opinion to a signal that already exists, for example on whether the work fits the task. It would need its own consent, because contents would leave the computer. Its text would be shown as an opinion and as evidence only. It would never raise a signal, set or change a severity, or trigger a command, because text written by an agent could steer it.

## Example

This is synthetic.

```json
{
  "schema_version": "0.3-draft", "type": "signal.raised", "rev": 58, "sent_at": "2027-01-05T09:09:30.100Z", "synthetic": true,
  "payload": {
    "signal_id": "51900000-0000-4000-8000-000000000001", "kind": "repetitive_tool_use", "status": "open",
    "agent_id": "a9e10000-0000-4000-8000-000000000001", "other_agent_id": null, "session_id": "s-1", "task_id": null,
    "method": "rule", "rule_id": "repeat_same_result", "rule_version": "1", "severity": "warning",
    "summary": "The same command gave the same result 4 times, and no file changed in between.",
    "facts": {"repeats": 4, "window_calls": 20, "results_compared": true},
    "evidence_event_ids": ["0b6f0a51-0000-4000-8000-000000000090", "0b6f0a51-0000-4000-8000-000000000093", "0b6f0a51-0000-4000-8000-000000000096", "0b6f0a51-0000-4000-8000-000000000099"],
    "possibly_incomplete": false, "raised_at": "2027-01-05T09:09:30.000Z", "updated_at": "2027-01-05T09:09:30.000Z",
    "cleared_at": null, "cleared_reason": null, "mark": null
  }
}
```

## Suggestions that are not in the brief

These are our own ideas, and nothing depends on them. A task reported as done without any check having run could be a signal of its own, because it needs only facts we already have. The same is true of an agent that has waited for approval for a long time. Both would be simple rules.

## Needed from Developer 1

- Show the summary, severity and evidence of a signal, and let the user mark it correct or wrong with the message signal.mark (signal_id, verdict).
- Keep signals distinct from states, and info distinct from serious.
- Show when a detection is warming up or unavailable, and why.
- Do not present positive_deviation or performance_degradation as proof about the quality of an agent.

## Assumptions

| ID | Label | Assumption |
|---|---|---|
| B-A-14 | assumed | Equal results give equal fingerprints once times and durations are taken out. If not, loops are missed. |
| B-A-15 | assumed | Turns of one agent are alike enough for a baseline. The simulation cannot show this. Recorded, consented sessions can. |
| B-A-16 | assumed | 30 to 60 turns are reached within days for a regular user. |

## Needs from other documents

| Document | What is assumed here | What breaks if it is wrong |
|---|---|---|
| 03 | Telemetry gives tokens for each request, when the user allows it | The statistic of detection 4, and part of 9 and 10 |
| 05 | result_digest, input_digest, changed_files, rule_hits, check_kind and project_ref | Detections 1 to 3 and 6 to 8 |
| 09 | alerts is the table for signals, and its status and evidence columns fit the fields above. It also needs method, rule_id, facts and other_agent_id. Marks are kept for 90 days. | Signals cannot be tested again, and marks are too few to count |
| 10 | The connector takes changing values out before making fingerprints, and one key is used for all agents on a computer | Detections 2, 3, 7 and 8 |
| 11 | Detections 1, 2, 3, 6 and 7 come first, because they need no history | The statistics would be shown before they mean anything |
