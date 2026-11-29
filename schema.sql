create table if not exists scenarios(id text primary key, data text not null, updated timestamptz default now());
create table if not exists tasks(id serial primary key, scenario_id text not null, title text not null, owner text, due date, status text default 'open', created timestamptz default now());
create table if not exists usage(scenario_id text, day date, n int default 0, primary key(scenario_id, day));
