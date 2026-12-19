CREATE SCHEMA ods;

-- Сохранённая выборка ods.orders из ДЗ2.
CREATE TABLE ods.orders (
    order_id uuid PRIMARY KEY,
    order_date timestamp NOT NULL,
    amount numeric(10, 2) NOT NULL,
    status text NOT NULL
);

\copy ods.orders (order_id, order_date, amount, status) FROM '/docker-entrypoint-initdb.d/orders.csv' WITH (FORMAT csv, HEADER true)

CREATE TABLE ods.changed_days (
    order_day date PRIMARY KEY
);

-- Если заказ сменил день, нужно пересчитать оба дня.
CREATE FUNCTION ods.mark_changed_days() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    IF TG_OP <> 'INSERT' THEN
        INSERT INTO ods.changed_days VALUES (OLD.order_date::date)
        ON CONFLICT DO NOTHING;
    END IF;

    IF TG_OP <> 'DELETE' THEN
        INSERT INTO ods.changed_days VALUES (NEW.order_date::date)
        ON CONFLICT DO NOTHING;
    END IF;

    RETURN NULL;
END;
$$;

CREATE TRIGGER mark_changed_days
AFTER INSERT OR UPDATE OR DELETE ON ods.orders
FOR EACH ROW EXECUTE FUNCTION ods.mark_changed_days();

\getenv bi_password BI_PASSWORD
CREATE ROLE bi_reader LOGIN PASSWORD :'bi_password';
