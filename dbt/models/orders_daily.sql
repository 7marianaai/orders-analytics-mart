{{
    config(
        materialized='incremental',
        incremental_strategy='append',
        pre_hook=[
            "lock table {{ source('ods', 'orders') }} in share row exclusive mode",
            "{% if is_incremental() %}delete from {{ this }} where order_day in (select order_day from {{ source('ods', 'changed_days') }}){% endif %}"
        ],
        post_hook=[
            "delete from {{ source('ods', 'changed_days') }}",
            "grant usage on schema {{ this.schema }} to bi_reader",
            "grant select on {{ this }} to bi_reader"
        ]
    )
}}

-- Гранулярность: день заказа × текущий статус.
select
    order_date::date as order_day,
    status,
    count(*) as order_count,
    sum(amount) as order_amount
from {{ source('ods', 'orders') }}
{% if is_incremental() %}
where order_date::date in (select order_day from {{ source('ods', 'changed_days') }})
{% endif %}
group by
    order_date::date,
    status
