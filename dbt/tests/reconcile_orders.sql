-- Сверяем каждую группу с ODS, включая пропавшие и лишние группы.
with expected as (
    select
        cast(order_date as date) as order_day,
        status,
        count(*) as order_count,
        sum(amount) as order_amount
    from {{ source('ods', 'orders') }}
    group by 1, 2
)
select
    order_day,
    status,
    actual.order_count as mart_count,
    expected.order_count as ods_count,
    actual.order_amount as mart_amount,
    expected.order_amount as ods_amount
from {{ ref('orders_daily') }} actual
full join expected using (order_day, status)
where actual.order_count is distinct from expected.order_count
   or actual.order_amount is distinct from expected.order_amount
