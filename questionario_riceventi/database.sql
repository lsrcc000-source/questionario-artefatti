create table if not exists public.risposte (
    id bigint generated always as identity primary key,
    created_at timestamptz not null default now(),
    artefatto text not null check (artefatto in ('A', 'B', 'C')),
    q1 smallint not null check (q1 between 1 and 5),
    q2 smallint not null check (q2 between 1 and 5)
);

alter table public.risposte enable row level security;
revoke all on table public.risposte from anon, authenticated;
grant select, insert on table public.risposte to service_role;
grant usage, select on sequence public.risposte_id_seq to service_role;
