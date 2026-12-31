create table tenants (
    tenant_id  uuid primary key default gen_random_uuid(),
    name       text not null,
    created_at timestamptz not null default now(),
    deleted_at timestamptz
);

create table users (
    user_id      uuid primary key default gen_random_uuid(),
    display_name text not null,
    created_at   timestamptz not null default now()
);

create table memberships (
    tenant_id uuid not null references tenants on delete cascade,
    user_id   uuid not null references users on delete cascade,
    role      text not null check (role in ('owner', 'member', 'viewer')),
    primary key (tenant_id, user_id)
);

create table connectors (
    tenant_id    uuid not null references tenants on delete cascade,
    connector_id uuid not null default gen_random_uuid(),
    label        text not null check (length(label) between 1 and 100),
    token_hash   bytea not null unique check (length(token_hash) = 32),
    version      text,
    status       text not null default 'active' check (status in ('active', 'paused', 'revoked')),
    synthetic    boolean not null default false,
    last_seen_at timestamptz,
    created_at   timestamptz not null default now(),
    revoked_at   timestamptz,
    primary key (tenant_id, connector_id)
);

grant select on tenants, users, memberships to puppet_app;
grant select, insert, update on connectors to puppet_app;

-- Row security. The setting is made for one transaction by the backend, from the credential only.
-- If it has not been made, the cast fails and the query returns an error, not everybody's rows.
do $$
declare t text;
begin
    foreach t in array array['tenants', 'memberships', 'connectors'] loop
        execute format('alter table %I enable row level security', t);
        execute format('alter table %I force row level security', t);
        execute format('create policy tenant_only on %I
            using (tenant_id = current_setting(''app.tenant_id'')::uuid)
            with check (tenant_id = current_setting(''app.tenant_id'')::uuid)', t);
    end loop;
end $$;

-- Users have no tenant column. A user is visible through a membership in the current tenant.
alter table users enable row level security;
alter table users force row level security;
create policy member_only on users
    using (exists (select 1 from memberships m where m.user_id = users.user_id));

-- The only way to look something up before the tenant is known.
create role puppet_lookup nologin bypassrls;
grant select (tenant_id, connector_id, token_hash, status) on connectors to puppet_lookup;
grant select (tenant_id, deleted_at) on tenants to puppet_lookup;
create function find_connector(hash bytea)
    returns table (tenant_id uuid, connector_id uuid, status text)
    language sql stable security definer set search_path = pg_catalog, public
    as $$ select c.tenant_id, c.connector_id, c.status
          from public.connectors c join public.tenants t using (tenant_id)
          where c.token_hash = hash and c.status <> 'revoked' and t.deleted_at is null $$;
alter function find_connector(bytea) owner to puppet_lookup;
revoke execute on function find_connector(bytea) from public;
grant execute on function find_connector(bytea) to puppet_app;
