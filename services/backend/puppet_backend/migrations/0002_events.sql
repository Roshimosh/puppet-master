alter table connectors add column disconnect_reason text; -- set by a clean goodbye, cleared by the next connection
alter table connectors add column disconnected_at timestamptz;

create table agents (
    tenant_id    uuid not null,
    agent_id     uuid not null,
    connector_id uuid not null,
    name         text not null,
    platform     text,
    project_ref  text not null,
    reports      jsonb not null,
    created_at   timestamptz not null,
    primary key (tenant_id, agent_id),
    foreign key (tenant_id, connector_id) references connectors on delete cascade
);

-- One row for each queue of a connector. Everything up to confirmed is stored, rejected or counted as lost.
create table streams (
    tenant_id    uuid not null,
    connector_id uuid not null,
    stream_id    uuid not null,
    confirmed    bigint not null default 0,
    catch_from   bigint not null default 0, -- while confirmed is below catch_to, old events are being read
    catch_to     bigint not null default 0,
    created_at   timestamptz not null default now(),
    connected_at timestamptz not null default now(),
    primary key (tenant_id, connector_id, stream_id),
    foreign key (tenant_id, connector_id) references connectors on delete cascade
);

create table events (
    tenant_id        uuid not null,
    event_id         uuid not null,
    connector_id     uuid not null,
    stream_id        uuid not null,
    sequence         bigint not null,
    agent_id         uuid, -- empty only for events.lost, which is about every agent of the connector
    session_id       text,
    turn_id          text,
    subagent_id      text,
    task_id          text,
    tool_call_id     text,
    command_id       text,
    caused_by        uuid,
    synthetic_run_id text,
    type             text not null,
    schema_version   text not null,
    occurred_at      timestamptz not null,
    received_at      timestamptz not null default now(),
    time_source      text not null,
    evidence         text not null,
    source           jsonb not null,
    payload          jsonb not null,
    primary key (tenant_id, event_id),
    unique (tenant_id, connector_id, stream_id, sequence),
    foreign key (tenant_id, connector_id, stream_id) references streams on delete cascade,
    foreign key (tenant_id, agent_id) references agents on delete cascade
);
create index events_by_agent on events (tenant_id, agent_id, occurred_at);

-- Numbers that were rejected, or that never came. The agent is empty when nobody knows whose they were.
create table event_gaps (
    tenant_id    uuid not null,
    connector_id uuid not null,
    stream_id    uuid not null,
    sequence     bigint not null,
    agent_id     uuid,
    noted_at     timestamptz not null default now(),
    primary key (tenant_id, connector_id, stream_id, sequence),
    foreign key (tenant_id, connector_id, stream_id) references streams on delete cascade,
    foreign key (tenant_id, agent_id) references agents on delete cascade
);

grant select, insert, update on agents, streams to puppet_app;
grant select, insert on events, event_gaps to puppet_app;

do $$
declare t text;
begin
    foreach t in array array['agents', 'streams', 'events', 'event_gaps'] loop
        execute format('alter table %I enable row level security', t);
        execute format('alter table %I force row level security', t);
        execute format('create policy tenant_only on %I
            using (tenant_id = current_setting(''app.tenant_id'')::uuid)
            with check (tenant_id = current_setting(''app.tenant_id'')::uuid)', t);
    end loop;
end $$;

-- The link has to tell a connector that it was revoked, so the lookup now returns revoked ones too. The caller checks the status.
drop function find_connector(bytea);
grant select (synthetic) on connectors to puppet_lookup;
create function find_connector(hash bytea)
    returns table (tenant_id uuid, connector_id uuid, status text, synthetic boolean)
    language sql stable security definer set search_path = pg_catalog, public
    as $$ select c.tenant_id, c.connector_id, c.status, c.synthetic
          from public.connectors c join public.tenants t using (tenant_id)
          where c.token_hash = hash and t.deleted_at is null $$;
alter function find_connector(bytea) owner to puppet_lookup;
revoke execute on function find_connector(bytea) from public;
grant execute on function find_connector(bytea) to puppet_app;
