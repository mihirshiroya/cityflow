create table if not exists ops.stock(sku text primary key, available int check(available>=0));
create table if not exists ops.reservation(
 id text primary key, sku text references ops.stock, qty int check(qty>0), released boolean default false
);
