# ДЗ3. Витрина заказов

Дашборд для менеджера интернет-магазина.

- Сколько заказов и какова их общая и средняя сумма?
- Как меняется сумма заказов по дням?
- Как сумма заказов распределена по статусам?

В [orders.csv](init/orders.csv) сохранены 10 заказов из `ods.orders` ДЗ2. PostgreSQL загружает файл при первом запуске. Для витрины и дашборда использованы примеры [семинара 5](https://github.com/boyar-vd/HSE_DE_2026/tree/46be9e9c99486a41ecac53d621cf7e51b5e056f9/lesson_5).

```text
CSV из ДЗ2 → ods.orders → dbt → dm.orders_daily → Superset
```

## Витрина

В `dm.orders_daily` одна строка на день оформления и текущий статус заказа. Ключ — `(order_day, status)`. Учитываются все статусы, включая отменённые заказы.

| Показатель | Расчёт |
|---|---|
| Заказы, шт. | `COUNT(*)` по дню и статусу |
| Сумма заказов, ₽ | `SUM(amount)` по дню и статусу |
| Средняя сумма заказа, ₽ | Сумма заказов / число заказов с учётом фильтра |

Храним готовые группы в таблице. Superset считает по ним итоги. Первый запуск dbt строит всю таблицу. Дальше dbt пересчитывает только изменившиеся дни. Для полного пересчёта добавьте `--full-refresh` к команде `dbt build`.

## Запуск

Нужны Docker с Compose v2 и браузер. Выполните команды из папки с этим README.

```bash
cp .env.example .env
docker compose build tools superset
docker compose up -d --wait postgres
docker compose run --rm tools dbt build
docker compose run --rm superset-init
docker compose up -d --wait superset
docker compose exec -T superset python /app/course_scripts/setup_bi.py
```

Откройте [дашборд Superset](http://127.0.0.1:13000/superset/dashboard/hw3-orders/). Логин и пароль берутся из `SUPERSET_ADMIN_USERNAME` и `SUPERSET_ADMIN_PASSWORD` в `.env`. Скрипт подключает Superset к `dm.orders_daily` в PostgreSQL.

## Дашборд и проверки

На дашборде три KPI и два графика суммы заказов — по дням и по статусам. Выберите `delivered` в фильтре «Статус» и нажмите **Apply filters**. Изменятся все пять карточек.

```bash
sh scripts/sql.sh < sql/01_result.sql
docker compose run --rm tools dbt build
sh scripts/sql.sh < sql/01_result.sql
sh scripts/sql.sh < sql/02_bi_check.sql
```

Все семь проверок dbt прошли. Они проверяют ключ, обязательные поля и статусы. Сумма и число заказов по каждой группе совпали с ODS.

До и после повтора в витрине 10 строк, 10 заказов и 61 603,26 ₽. Для `delivered` в Superset и SQL получились 4 заказа, 20 863,81 ₽ и средняя сумма 5 215,95 ₽. [Результаты проверок](evidence/build.txt)

![Дашборд с фильтром delivered](evidence/dashboard-delivered.png)

## Дополнение. Инкрементальное обновление

Триггер отмечает дни с изменениями в `ods.changed_days`. При переносе заказа отмечаются обе даты. dbt заменяет строки за эти дни и очищает список.

```bash
sh scripts/sql.sh < sql/03_changes.sql
docker compose run --rm tools dbt build
sh scripts/sql.sh < sql/01_result.sql

# Повтор пакета
sh scripts/sql.sh < sql/03_changes.sql
docker compose run --rm tools dbt build
sh scripts/sql.sh < sql/01_result.sql

# Возврат к исходным данным
sh scripts/sql.sh < sql/04_restore.sql
docker compose run --rm tools dbt build
```

В тесте добавился заказ за 6 октября. Другой заказ перенесли с 14 на 25 октября и изменили его сумму. Группа за 14 октября исчезла. Остальные дни не изменились. После повтора остались те же 11 заказов на 62 796,58 ₽. [Лог обновления](evidence/incremental.txt)
