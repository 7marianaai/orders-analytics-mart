SELECT table_schema, table_name, table_type
FROM information_schema.tables
WHERE table_schema = 'dm' AND table_name = 'orders_daily';

SELECT order_day, status, order_count, order_amount
FROM dm.orders_daily
ORDER BY order_day, status;

SELECT count(*) AS mart_rows,
       sum(order_count) AS orders,
       sum(order_amount) AS amount,
       round(sum(order_amount) / nullif(sum(order_count), 0), 2) AS average_order,
       md5(string_agg(orders_daily::text, ',' ORDER BY order_day, status)) AS checksum
FROM dm.orders_daily;
