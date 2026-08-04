{% macro in_month(col) %}
  ({{ col }} >= timestamp '{{ var("period_start") }}' and {{ col }} < timestamp '{{ var("period_end") }}')
{% endmacro %}
