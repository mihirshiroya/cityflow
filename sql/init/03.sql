create table if not exists staging.events(
 source text,event_id text,request_id text not null,payload jsonb not null,
 is_synthetic boolean default true, primary key(source,event_id)
);
create index if not exists request_idx on staging.events(request_id);
