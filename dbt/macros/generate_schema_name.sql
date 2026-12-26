{% macro generate_schema_name(custom_schema_name, node) -%}
    {{ target.schema if custom_schema_name is none else custom_schema_name | trim }}
{%- endmacro %}

{% macro check_schemas() %}
    {% for name in ['staging', 'core', 'mart'] %}
        {% if generate_schema_name(name, none) != name %}
            {{ exceptions.raise_compiler_error("Unexpected schema for " ~ name) }}
        {% endif %}
    {% endfor %}
{% endmacro %}
