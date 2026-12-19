-- Те же условия, что в Superset при выборе delivered.
SELECT sum(order_count) AS orders,
       sum(order_amount) AS amount,
       round(sum(order_amount) / nullif(sum(order_count), 0), 2) AS average_order
FROM dm.orders_daily
WHERE status = 'delivered';

SELECT order_day, sum(order_amount) AS amount
FROM dm.orders_daily
WHERE status = 'delivered'
GROUP BY order_day
ORDER BY order_day;

SELECT status, sum(order_amount) AS amount
FROM dm.orders_daily
WHERE status = 'delivered'
GROUP BY status;

-- Независимая сверка по деталям.
SELECT count(*) AS orders, sum(amount) AS amount, round(avg(amount), 2) AS average_order
FROM ods.orders
WHERE status = 'delivered';
