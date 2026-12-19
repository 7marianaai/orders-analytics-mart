BEGIN;

DELETE FROM ods.orders
WHERE order_id = '00000000-0000-0000-0000-000000000301';

UPDATE ods.orders
SET order_date = '2026-10-14 23:04:49', amount = 4806.68
WHERE order_id = 'b437bdb5-a511-49bb-a060-a72424114258'
  AND order_date = '2026-10-25 23:04:49';

COMMIT;
