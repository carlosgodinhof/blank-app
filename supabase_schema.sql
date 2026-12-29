-- Execute este script no SQL Editor do seu projeto Supabase

create table if not exists events (
    id text primary key,
    title text not null,
    type text default 'Treino Semanal',
    status text default 'Confirmado',
    date text not null,
    time text default '19:30',
    location text default '',
    maps_url text default '',
    route_url text default '',
    distance text default '',
    pace text default 'Todos os ritmos',
    leader text default '',
    max_participants integer default 0,
    participants jsonb default '[]'::jsonb,
    coffee_spot text default '',
    photos_url text default '',
    description text default '',
    created_at text default '',
    updated_at text default ''
);

create table if not exists polls (
    id text primary key,
    question text not null,
    options jsonb default '[]'::jsonb,
    active boolean default true,
    created_at text default ''
);

create table if not exists run_logs (
    id text primary key,
    athlete text not null,
    date text not null,
    distance_km double precision not null,
    pace text default '',
    feeling text default 'Bom',
    notes text default '',
    created_at text default ''
);

-- Permitir leitura e escrita com a chave pública (anon/publishable)
alter table events disable row level security;
alter table polls disable row level security;
alter table run_logs disable row level security;
