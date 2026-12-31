create table commands (
    tenant_id          uuid not null references tenants on delete cascade,
    command_id         uuid not null, -- made by the web client
    number             bigint generated always as identity, -- the order in which they were recorded
    agent_id           uuid not null,
    session_id         text,
    type               text not null check (type in ('feedback.corrective', 'feedback.positive', 'task.assign', 'message.send', 'pause', 'resume', 'disconnect', 'cancel')),
    body               jsonb not null, -- as the user typed it. This is the saved instruction or feedback.
    issued_by          uuid not null,
    status             text not null default 'pending' check (status in ('pending', 'acknowledged', 'succeeded', 'failed', 'unsupported', 'timed_out')),
    reason             text,
    outcome_known      boolean not null default true check (outcome_known or status = 'timed_out'),
    issued_at          timestamptz not null,
    expires_at         timestamptz, -- empty only while a task waits for another one
    acknowledged_at    timestamptz,
    handed_over_at     timestamptz,
    delivered_at       timestamptz,
    finished_at        timestamptz,
    confirmed_by       text check (confirmed_by in ('platform', 'connector')),
    acted_on           text check (acted_on in ('yes', 'no', 'unknown')),
    late_result        text check (late_result in ('succeeded', 'failed', 'unsupported', 'timed_out')),
    flagged            boolean not null default false, -- a success arrived without an acknowledgement
    sent_to            uuid, -- the queue of the connector that it was sent to
    withdraw_requested boolean not null default false,
    primary key (tenant_id, command_id),
    foreign key (tenant_id, agent_id) references agents on delete cascade,
    check ((finished_at is not null) = (status not in ('pending', 'acknowledged'))),
    check (expires_at is not null or type = 'task.assign')
);
create index commands_open on commands (tenant_id, expires_at) where status in ('pending', 'acknowledged');

create function keep_command_rules() returns trigger language plpgsql set search_path = pg_catalog, public as $$
begin
    if tg_op = 'INSERT' then
        if new.status <> 'pending' then
            raise integrity_constraint_violation using message = 'a command starts as pending';
        end if;
        return new;
    end if;
    if (new.command_id, new.number, new.agent_id, new.session_id, new.type, new.body, new.issued_by, new.issued_at)
        is distinct from (old.command_id, old.number, old.agent_id, old.session_id, old.type, old.body, old.issued_by, old.issued_at)
        or (old.expires_at is not null and new.expires_at is distinct from old.expires_at) then
        raise integrity_constraint_violation using message = 'what was asked cannot change';
    end if;
    if old.finished_at is not null and (new.status, new.reason, new.outcome_known, new.finished_at, new.delivered_at, new.confirmed_by)
        is distinct from (old.status, old.reason, old.outcome_known, old.finished_at, old.delivered_at, old.confirmed_by) then
        raise integrity_constraint_violation using message = 'a final status cannot change';
    end if;
    if (old.status = 'acknowledged' and new.status = 'pending')
        or (old.status = 'pending' and new.status = 'succeeded' and new.type <> 'feedback.positive') then
        raise integrity_constraint_violation using message = 'a status goes forward, one step at a time';
    end if;
    return new;
end $$;
create trigger command_rules before insert or update on commands for each row execute function keep_command_rules();

-- Who did what, with identifiers and without content. The backend may add rows and read them.
create table audit (
    tenant_id     uuid not null references tenants on delete cascade,
    audit_id      bigint not null, -- counts from 1 in each tenant, so a gap shows
    at            timestamptz not null default now(),
    actor_kind    text not null check (actor_kind in ('user', 'system')),
    actor_id      text,
    action        text not null,
    target_kind   text not null,
    target_id     text,
    command_id    uuid,
    outcome       text not null,
    previous_hash bytea,
    hash          bytea not null,
    primary key (tenant_id, audit_id)
);

create function chain_audit() returns trigger language plpgsql set search_path = pg_catalog, public as $$
declare last record;
begin
    perform pg_advisory_xact_lock(4713, hashtext(new.tenant_id::text)); -- one after the other, or the chain would fork
    select a.audit_id, a.hash into last from audit a where a.tenant_id = new.tenant_id order by a.audit_id desc limit 1;
    new.audit_id := coalesce(last.audit_id, 0) + 1;
    new.previous_hash := last.hash;
    new.hash := sha256(coalesce(last.hash, '') || convert_to(jsonb_build_array(new.tenant_id, new.audit_id, extract(epoch from new.at), new.actor_kind,
        new.actor_id, new.action, new.target_kind, new.target_id, new.command_id, new.outcome)::text, 'UTF8'));
    return new;
end $$;
create trigger audit_chain before insert on audit for each row execute function chain_audit();

-- In the database, so that no path through the code can forget it.
create function audit_command() returns trigger language plpgsql set search_path = pg_catalog, public as $$
begin
    insert into audit (tenant_id, audit_id, actor_kind, actor_id, action, target_kind, target_id, command_id, outcome, hash)
    values (new.tenant_id, 0, case tg_op when 'INSERT' then 'user' else 'system' end, case tg_op when 'INSERT' then new.issued_by::text end,
            new.type, 'agent', new.agent_id::text, new.command_id, case tg_op when 'INSERT' then 'recorded' else new.status end, '');
    return null;
end $$;
create trigger command_recorded after insert on commands for each row execute function audit_command();
create trigger command_finished after update on commands for each row when (old.finished_at is null and new.finished_at is not null) execute function audit_command();

grant select, insert, update on commands to puppet_app;
grant select, insert on audit to puppet_app;

do $$
declare t text;
begin
    foreach t in array array['commands', 'audit'] loop
        execute format('alter table %I enable row level security', t);
        execute format('alter table %I force row level security', t);
        execute format('create policy tenant_only on %I
            using (tenant_id = current_setting(''app.tenant_id'')::uuid)
            with check (tenant_id = current_setting(''app.tenant_id'')::uuid)', t);
    end loop;
end $$;
