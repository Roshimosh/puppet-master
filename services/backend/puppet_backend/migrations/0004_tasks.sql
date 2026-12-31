-- A task is the task.assign command with the same identifier. Here is what became of it afterwards.
create table tasks (
    tenant_id    uuid not null,
    task_id      uuid not null,
    agent_id     uuid not null,
    title        text not null,
    check_kind   text check (check_kind in ('test', 'build', 'lint', 'typecheck')),
    started_at   timestamptz,
    basis        text check (basis in ('agent_reported', 'check_passed', 'user_accepted')), -- why it counts as finished
    finished_at  timestamptz,
    cancelled_at timestamptz, -- its turn was cancelled
    primary key (tenant_id, task_id),
    foreign key (tenant_id, task_id) references commands on delete cascade,
    foreign key (tenant_id, agent_id) references agents on delete cascade,
    check ((basis is null) = (finished_at is null)),
    check (basis is null or cancelled_at is null)
);

create table task_dependencies (
    tenant_id  uuid not null,
    task_id    uuid not null,
    depends_on uuid not null,
    primary key (tenant_id, task_id, depends_on),
    foreign key (tenant_id, task_id) references tasks on delete cascade,
    foreign key (tenant_id, depends_on) references tasks on delete cascade
);
create index tasks_waiting_for on task_dependencies (tenant_id, depends_on);

-- A task can only wait for one that was recorded before it, so there is never a circle.
create function refuse_circles() returns trigger language plpgsql set search_path = pg_catalog, public as $$
begin
    if not exists (select from commands t, commands d where (t.tenant_id, t.command_id) = (new.tenant_id, new.task_id)
                   and (d.tenant_id, d.command_id) = (new.tenant_id, new.depends_on) and d.number < t.number) then
        raise integrity_constraint_violation using message = 'this could make a circle of tasks';
    end if;
    return new;
end $$;
create trigger no_circles before insert or update on task_dependencies for each row execute function refuse_circles();

grant select, insert, update on tasks to puppet_app;
grant select, insert on task_dependencies to puppet_app;

do $$
declare t text;
begin
    foreach t in array array['tasks', 'task_dependencies'] loop
        execute format('alter table %I enable row level security', t);
        execute format('alter table %I force row level security', t);
        execute format('create policy tenant_only on %I
            using (tenant_id = current_setting(''app.tenant_id'')::uuid)
            with check (tenant_id = current_setting(''app.tenant_id'')::uuid)', t);
    end loop;
end $$;
