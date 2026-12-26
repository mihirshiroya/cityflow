create table if not exists staging.requests(
 request_id text primary key, state jsonb not null,is_synthetic boolean default true
);
