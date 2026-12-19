select order_day, status
from {{ ref('orders_daily') }}
group by order_day, status
having count(*) > 1
