create table if not exists ml.score(
 kind text,version text,cutoff timestamptz,target timestamptz,entity text,
 zone text,service text,value numeric not null,is_synthetic boolean default true,
 primary key(kind,version,cutoff,target,entity)
);
