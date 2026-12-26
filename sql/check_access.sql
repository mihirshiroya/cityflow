begin;
set local role cityflow_report;
select count(*) from mart.public_requests;
do $$ begin
 if has_schema_privilege(current_user,'core','USAGE')
 or has_schema_privilege(current_user,'cityflow_previous','USAGE')
 or has_table_privilege(current_user,'mart.mart_request','SELECT')
 or exists(select from mart.customer_groups where customers<10)
 or exists(select from mart.risk_groups where customers<10)
 then raise exception 'unexpected report access'; end if;
end $$;
rollback;

begin;
set local role cityflow_report;
do $$
declare t text;
begin
 foreach t in array array['public_requests','workforce','mart_stockouts','mart_holds',
 'customer_groups','risk_groups','mart_zone_hour','mart_supply','demand','staffing','baseline','refresh'] loop
  execute format('select * from mart.%I limit 0',t);
 end loop;
 if exists(select from information_schema.columns where table_schema='mart'
           and column_name in ('customer_id','rider_id','reason','payload'))
 or exists(select from mart.public_requests where service='pharmacy' and finished is null and status<>'pending')
 then raise exception 'restricted fields visible'; end if;
end $$;
rollback;
