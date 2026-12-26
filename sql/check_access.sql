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
