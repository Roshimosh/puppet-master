# 09. Database schema and retention

Status: draft for review, 2027-01-01. Lead: Developer 2. It answers item 9 of the brief and stores the agent profile in section 3.

PostgreSQL is the only permanent store. The first release has one user and therefore one tenant, but every table carries a tenant so that SaaS does not need a rewrite. All web pages were read on 2027-01-01.

## Rules for every table

1. Every table except tenants and users has a tenant_id that may not be empty.
2. Every primary key and every foreign key includes tenant_id. A row therefore cannot point at another tenant's row, even through a mistake in the code. PostgreSQL's own checks of unique and foreign keys bypass row security and can reveal that a hidden row exists ([documentation](https://www.postgresql.org/docs/current/ddl-rowsecurity.html)), and keys that include the tenant prevent that too.
3. Identifiers are random UUIDs made by us. Identifiers from an agent platform are stored in separate columns and are never used as keys.
4. Times are stored in UTC. An event keeps the time it happened and the time it arrived.
5. No table has a column for file contents, command output, prompts or the agent's replies. Document 10 explains what is kept instead.
6. Columns that hold flexible data as JSON are checked against a schema before saving, and unknown keys are refused.

## Where the tenant comes from

The backend looks up the credential on the connection, finds the tenant it belongs to, and sets that tenant for one database transaction. Every query in the transaction is limited by row security.

No event, command or web message has a tenant field. One that arrives with such a field is rejected and counted, as document 05 also requires. A connector's credential also fixes its connector_id, so it can report only on its own agents.

```sql
-- Applied to every table that has a tenant_id
ALTER TABLE events ENABLE ROW LEVEL SECURITY;
ALTER TABLE events FORCE ROW LEVEL SECURITY;
CREATE POLICY tenant_only ON events
  USING (tenant_id = current_setting('app.tenant_id')::uuid)
  WITH CHECK (tenant_id = current_setting('app.tenant_id')::uuid);
```

If the tenant has not been set, the query fails and does not return everything. Superusers and roles with BYPASSRLS always bypass row security, and a table's owner does too unless it is forced ([documentation](https://www.postgresql.org/docs/current/ddl-rowsecurity.html)). The backend must therefore connect as an ordinary role that owns nothing. A second role, used only for upgrades, owns the tables.

Looking up a credential has to happen before a tenant is known. One database function does this. It takes the hash of a token and returns only the tenant and connector it belongs to.

## Tables in the first release

### People and connections

| Table | Main columns |
|---|---|
| tenants | tenant_id, name, created_at, deleted_at |
| users | user_id, display_name, created_at. The first release has one row and needs no email address. |
| memberships | tenant_id, user_id, role (owner, member or viewer) |
| classrooms | tenant_id, classroom_id, name, theme, created_at |
| connectors | tenant_id, connector_id, label, token_hash, version, status (active, paused or revoked), synthetic, last_seen_at, created_at, revoked_at |
| consents | tenant_id, consent_id, agent_id or project_id, level (basic or details), text_version, granted_at, withdrawn_at |

### Agents and their profiles

| Table | Main columns |
|---|---|
| projects | tenant_id, project_id, label chosen by the user, folder_fingerprint. The real folder path stays in the connector. |
| agents | tenant_id, agent_id, classroom_id, connector_id, project_id, platform, desk_position, state, state_reason, state_since, state_event_id, state_facts (JSON, the separate facts from which document 05 picks the state), capabilities (JSON), created_at, archived_at |
| agent_profiles | tenant_id, agent_id, version, name, appearance (JSON), role, responsibilities, instructions, expected_outcomes, created_at |
| profile_rules | tenant_id, rule_id, agent_id, kind (allowed folder, allowed tool, forbidden action, time limit, token limit or cost limit), value, on_match (report or block), enabled |
| knowledge_refs | tenant_id, ref_id, agent_id, title, kind (link or project path), location. It points to material and does not copy it. |

These tables hold the ten profile items in section 3 of the brief:

| Item in the brief | Where it is stored |
|---|---|
| Name and character appearance | agent_profiles.name and appearance. Developer 1 owns the format of appearance. |
| Role and responsibilities | agent_profiles |
| Knowledge and reference material | knowledge_refs |
| Instructions and behavioural guidelines | agent_profiles.instructions |
| Assigned tasks | tasks |
| Permitted tools and actions | profile_rules |
| Expected outcomes | agent_profiles.expected_outcomes for the agent, tasks.expected_outcome for one task |
| Performance history | agent_daily, calculated from runs and events |
| Task dependencies | task_dependencies |
| Feedback history | feedback |

A profile belongs to Puppet Master. Saving one does not edit the agent's own settings, instruction files or memory. The interface must say which parts take effect and how, because the brief asks us to preserve the agent's existing configuration. A new version is saved with each change, so an old alert can be read against the rules that applied at the time.

### Activity

| Table | Main columns |
|---|---|
| runs | tenant_id, run_id, agent_id, platform_session_id, model, started_at, ended_at, end_reason, tokens_in, tokens_out, cost_estimate. The last three are empty when the platform does not report them. |
| events | The envelope of document 05: tenant_id, event_id, connector_id, stream_id, seq, agent_id, run_id, turn_id, subagent_id, type, version, occurred_at, received_at, time_source, evidence, source (JSON), data (JSON). Copied out of data for searching: tool_call_id, input_digest, outcome. |
| file_touch | tenant_id, event_id, agent_id, run_id, project_id, path inside the project, operation (read, write or delete), occurred_at |
| agent_daily | tenant_id, agent_id, day, and totals for runs, tool calls, failures, active time, tokens and alerts |

The primary key of events is tenant_id and event_id, and tenant_id, stream_id and seq together must also be unique. The connector makes all of them, so inserting the same event twice has no effect. The data column is checked against the schema for that event type and version, so it can hold only the fields document 05 lists. Heartbeats are not stored.

Sample data and the event simulator use a connector marked synthetic. The mark follows the credential, so no event can claim to be real or synthetic by itself.

A fingerprint is a keyed hash made on the user's computer. It shows that two inputs were the same without revealing either. Document 10 describes the key.

### Work, commands and judgement

| Table | Main columns |
|---|---|
| tasks | tenant_id, task_id, agent_id, title, description, expected_outcome, status, created_at, finished_at |
| task_dependencies | tenant_id, task_id, depends_on_task_id. A check refuses circles. |
| commands | tenant_id, command_id, agent_id, run_id, interaction, body, issued_by, status, created_at, acknowledged_at, delivered_at, finished_at, expires_at, result_reason, delivered_event_id, acted_on (yes, no or cannot tell) |
| feedback | tenant_id, feedback_id, agent_id, run_id, event_id, command_id, polarity (positive or corrective), text, scope (this session or later sessions), created_at |
| alerts | tenant_id, alert_id, agent_id, run_id, detection (1 to 10), rule_version, severity, summary, status, created_at, resolved_at |
| alert_evidence | tenant_id, alert_id, event_id or review_id |
| alert_marks | tenant_id, alert_id, user_id, verdict (correct or wrong), created_at |
| reviews | tenant_id, review_id, agent_id, model, opinion, confidence, input_event_ids, tokens, created_at. Only used when the user turns on language model reviews. |
| audit | tenant_id, audit_id, at, actor_kind, actor_id, action, target_kind, target_id, outcome, previous_hash, hash |

A command's status changes only forwards: from pending to acknowledged, and then to one final status. It may also go from pending directly to unsupported, failed or timed out. The database enforces this with a trigger, so an error in the code cannot turn a timed-out command into a success.

The backend's role may add audit rows and read them, but may not change or delete them. Each row includes a hash of the one before it, which makes a change visible. This stops the interface from editing the record. It does not stop someone who controls the computer and its database, and we should not claim that it does.

### Tables that wait for SaaS

Plans, subscriptions, usage counters, invitations and organisation sign-in are not created now, because nothing would use them. Adding them later does not change the tables above. Card details would never be stored, only the payment provider's identifiers.

## Names and columns from documents 05 and 06

The contract was finished after this document. The migrations of B1 step 4 follow the contract where the two differ:

- events uses sequence, payload and schema_version for seq, data and version, and keeps the platform's session_id as text. The runs table keeps our own run_id as its key.
- commands gains handed_over_at, confirmed_by, outcome_known and late_result. A task that waits for another task may have a pending command without expires_at.
- alerts gains method, rule_id, facts and other_agent_id. The contract calls them signals.
- Saved instructions (D-G14) are kept until the user deletes them, with the same scope column as feedback.

## Indexes

Four are enough to begin with: events by agent and time, events by input_digest and time, file_touch by path and time, and commands by status and expires_at. All begin with tenant_id. Others should be added when a measured query is slow. Splitting events into monthly parts is worth doing only when deleting old rows becomes slow, which is unlikely at the volumes in document 12.

Two agents changing the same file are found without Neo4j, by joining file_touch to itself:

```sql
SELECT a.path, a.agent_id, b.agent_id AS other_agent
FROM file_touch a
JOIN file_touch b
  ON b.tenant_id = a.tenant_id AND b.project_id = a.project_id AND b.path = a.path
 AND b.agent_id > a.agent_id
 AND b.occurred_at BETWEEN a.occurred_at - interval '30 minutes'
                       AND a.occurred_at + interval '30 minutes'
WHERE a.operation = 'write' AND b.operation = 'write';
```

## Retention

These are proposed defaults. The user can shorten all of them and lengthen the first two.

| Data | Kept for | Reason |
|---|---|---|
| Events, file_touch and runs | 30 days | Long enough for baselines and for looking back at a problem |
| Alerts, evidence, marks, commands and reviews | 90 days | Needed to measure how often a detection is wrong |
| agent_daily | 365 days | Small totals that show performance over time |
| Profiles, rules, tasks and feedback | Until the user deletes them | The user wrote them |
| Audit | 365 days | A record of what was done, with identifiers and no content |
| Consents | As long as any data collected under them, and then with the audit | Shows that collection was allowed |
| Connector queue on disk | Until accepted by the backend, at most 24 hours or 50 MB | It only covers interruptions |
| Program logs | 7 days | They contain no event content |

A daily job deletes what has expired. When an event expires but its alert remains, the alert keeps its written summary and shows that the evidence has expired. If the job has not succeeded for two days, the interface says so.

Data sent to a language model provider follows the provider's rules. Anthropic deletes API inputs and outputs within 30 days by default, with exceptions that include use policy violations and legal duties ([Anthropic](https://privacy.claude.com/en/articles/7996866-how-long-do-you-store-my-organization-s-data)).

## Export

The user can export one agent, one project or everything. The result is a zip file with one JSON Lines file for each table, and a plain description of every column. It includes the user's feedback, tasks, profiles, alerts, commands and audit. It leaves out token hashes, fingerprint keys and anything belonging to another tenant. The test is that the row counts in the file match the database, and that a scan for a second tenant's marker finds nothing.

## Deletion

| The user deletes | What happens, in order |
|---|---|
| One agent | Collection stops at the connector, its queue is cleared for that agent, and the agent's rows are deleted from every table. The audit keeps one entry with the agent's identifier and no name. |
| One project | The same, for each agent in the project |
| Everything, keeping the program | All of the tenant's rows are deleted, including the audit. The connector's token is revoked and its fingerprint key is replaced. |
| The program | Hooks are removed from each agent's settings first. Then the token, key, queue, logs and the whole database folder are deleted. |

The backend's ordinary role cannot delete audit rows. Deleting everything, and removing audit rows older than 365 days, is done by one database function that the table owner provides and that does nothing else.

Stopping collection first matters, because a queued event could otherwise bring a deleted agent back. The backend also keeps a list of deleted agent identifiers for 24 hours, the longest time an event can stay queued, and refuses events for them.

PostgreSQL does not erase a deleted row from the disk at once. After a deletion the backend runs VACUUM, and copies may remain in the write-ahead log until it is reused. The interface should say "deleted from Puppet Master" and not "securely erased". Only removing the program deletes the database files themselves. If SaaS keeps backups, deleted data will also remain in them until they expire, and the privacy notice must give that time.

## Tests

1. Create two tenants with the same data. For every table, try to read, change, insert and link to the other tenant's rows. Every attempt must fail, including those made without setting a tenant.
2. Send events that contain a tenant field, another connector's identifier and another tenant's agent identifier. The first must be rejected, and none may change where data is stored.
3. List all tables from the database itself, and fail if any table with tenant_id lacks forced row security. This catches tables added later.
4. Delete an agent while its connector is offline with events queued, then reconnect. No row for that agent may return.
5. Remove the program and check that no hook, token, queue, log or database folder remains.
6. Try to change and delete an audit row as the backend's role. Both must be refused.

## Needs from other documents

| Document | What is assumed here | What breaks if it is wrong |
|---|---|---|
| 05 | The envelope and types in the draft read on 2027-01-01 stay as they are | Columns and repeat handling change |
| 06 | The command statuses are as in the shared vocabulary, with delivered and acted on as separate facts | The status trigger changes |
| 07 | Detections need the columns above and 30 days of history, and are numbered 1 to 10 in the order of section 6 of the brief | More columns or longer retention |
| 08 | Appearance and desk position fit in small JSON and number columns | The profile table changes |
| 10 | Consent has two levels, basic and details | The consents table and events.details change |

## Assumptions

| ID | Assumption | How to settle it |
|---|---|---|
| C-A-006 | 30 days of events is enough for the baselines in document 07. | Developer 2 checks against that document |
| C-A-007 | Each platform's session identifier is stable for the length of a session. | Document 03 |
| C-A-008 | A daily deletion on one table is fast enough at 1.3 million events a month. | Measure with synthetic data |
