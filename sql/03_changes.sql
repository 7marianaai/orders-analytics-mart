BEGIN;

-- Новый заказ в уже существующей группе.
INSERT INTO ods.orders (order_id, order_date, amount, status)
VALUES ('00000000-0000-0000-0000-000000000301', '2026-10-06 10:00:00', 1000.00, 'processing')
ON CONFLICT (order_id) DO NOTHING;

-- Перенос заказа на другой день с исправлением суммы.
UPDATE ods.orders
SET order_date = '2026-10-25 23:04:49', amount = 5000.00
WHERE order_id = 'b437bdb5-a511-49bb-a060-a72424114258'
  AND order_date = '2026-10-14 23:04:49';

COMMIT;

SELECT order_day FROM ods.changed_days ORDER BY order_day;
