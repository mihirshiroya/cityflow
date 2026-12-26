create schema if not exists raw;
create schema if not exists staging;
create schema if not exists core;
create schema if not exists mart;
create schema if not exists ops;
create schema if not exists ml;

create table if not exists raw.event_batch(
 batch_id text primary key, source text not null, load_time timestamptz not null default now(),
 is_synthetic boolean not null default true check(is_synthetic)
);
create or replace function raw.immutable() returns trigger language plpgsql as $$
begin raise exception 'append only'; end $$;

do $$
declare t text;
begin
 foreach t in array array['event','ledger','rider_interval','basket_line','stock_snapshot','catalog_view','quote','event_batch'] loop
  if t <> 'event_batch' then
   execute format('create table if not exists raw.%I (
    arrival bigint generated always as identity primary key,
    batch_id text not null references raw.event_batch, payload jsonb not null,
    is_synthetic boolean not null default true check(is_synthetic))',t);
  end if;
  execute format('create or replace trigger immutable before update or delete or truncate on raw.%I
   for each statement execute function raw.immutable()',t);
 end loop;
end $$;

create table if not exists ops.checkpoint(source text primary key, watermark timestamptz not null);
create table if not exists ops.exception_queue(
 source_ref text, reason text, payload jsonb not null, recorded_at timestamptz default now(),
 is_synthetic boolean default true, primary key(source_ref,reason)
);
create table if not exists ops.pipeline_run(
 id bigint generated always as identity primary key, started timestamptz default now(),
 finished timestamptz, status text not null, detail text
);
