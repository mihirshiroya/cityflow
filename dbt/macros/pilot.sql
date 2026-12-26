{% macro local(ts) %}({{ ts }} at time zone '{{ env_var("CITYFLOW_TZ","Asia/Kolkata") }}'){% endmacro %}

{% macro landing(feed,keys) %}
select distinct on ({{ keys }}) payload as p, is_synthetic
from raw.{{ feed }}
order by {{ keys }}, arrival
{% endmacro %}
