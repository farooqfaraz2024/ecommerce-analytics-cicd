-- Use the folder schema (raw, staging, marts) as-is instead of
-- prefixing it with the target schema (dbt's default behaviour).
{% macro generate_schema_name(custom_schema_name, node) -%}
    {%- if custom_schema_name is none -%}{{ target.schema }}{%- else -%}{{ custom_schema_name | trim }}{%- endif -%}
{%- endmacro %}
