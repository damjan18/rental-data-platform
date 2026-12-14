{# channel feeds send dates as YYYY-MM-DD or DD.MM.YYYY #}
{% macro parse_flexible_date(column) %}
    coalesce(
        try(cast({{ column }} as date)),
        try(cast(date_parse({{ column }}, '%d.%m.%Y') as date))
    )
{% endmacro %}