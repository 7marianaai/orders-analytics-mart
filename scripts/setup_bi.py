"""Подключение, dataset, метрики и дашборд по примеру занятия 5."""

import json
import os
from urllib.parse import quote_plus

from superset.app import create_app
from superset import db, security_manager

TITLE = "Заказы интернет-магазина"
SLUG = "hw3-orders"
METRICS = [
    ("order_amount", "Сумма заказов, ₽", "SUM(order_amount)", ",.2f"),
    ("order_count", "Заказы, шт.", "SUM(order_count)", ",.0f"),
    ("average_order", "Средняя сумма заказа, ₽", "SUM(order_amount) / NULLIF(SUM(order_count), 0)", ",.2f"),
]


def main():
    app = create_app()
    with app.app_context():
        from superset.models.core import Database
        from superset.connectors.sqla.models import SqlaTable, SqlMetric
        from superset.models.slice import Slice
        from superset.models.dashboard import Dashboard
        admin = security_manager.find_user(username=os.environ["SUPERSET_ADMIN_USERNAME"])
        if not admin:
            raise RuntimeError("Сначала выполните docker compose run --rm superset-init")
        # Регистрируем подключение только на чтение к аналитической базе.
        database = db.session.query(Database).filter_by(database_name="ДЗ3 — витрина заказов").one_or_none()
        if database is None:
            database = Database(database_name="ДЗ3 — витрина заказов", expose_in_sqllab=True)
            database.sqlalchemy_uri = (
                f"postgresql+psycopg2://bi_reader:{quote_plus(os.environ['BI_PASSWORD'])}"
                f"@postgres:5432/{quote_plus(os.environ['POSTGRES_DB'])}"
            )
            db.session.add(database)
            db.session.flush()

        # Dataset хранит описание таблицы; сами строки остаются в PostgreSQL.
        dataset = db.session.query(SqlaTable).filter_by(database_id=database.id,
            schema="dm", table_name="orders_daily").one_or_none()
        if dataset is None:
            dataset = SqlaTable(database=database, schema="dm", table_name="orders_daily",
                owners=[admin], main_dttm_col="order_day")
            db.session.add(dataset)
            db.session.flush()
        dataset.fetch_metadata()
        dataset.main_dttm_col = "order_day"
        dataset.description = "Одна строка на день заказа и текущий статус. Суммы в рублях."
        for name, label, expression, fmt in METRICS:
            metric = next((m for m in dataset.metrics if m.metric_name == name), None)
            if metric is None:
                metric = SqlMetric(metric_name=name, table=dataset)
                db.session.add(metric)
            metric.verbose_name = label
            metric.expression = expression
            metric.d3format = fmt
        db.session.flush()

        # Все графики используют одни и те же сохранённые метрики dataset.
        common = {"datasource": f"{dataset.id}__table", "time_range": "No filter",
            "granularity_sqla": "order_day", "adhoc_filters": [], "row_limit": 1000}
        specs = [
            ("Сумма заказов, ₽", "big_number_total", {"metric": "order_amount", "y_axis_format": ",.2f"}),
            ("Заказы, шт.", "big_number_total", {"metric": "order_count", "y_axis_format": ",.0f"}),
            ("Средняя сумма заказа, ₽", "big_number_total", {"metric": "average_order", "y_axis_format": ",.2f"}),
            ("Сумма заказов по дням", "echarts_timeseries_bar", {"metrics": ["order_amount"],
                "x_axis": "order_day", "time_grain_sqla": "P1D", "groupby": [],
                "x_axis_time_format": "%d.%m",
                "y_axis_format": ",.0f"}),
            ("Сумма заказов по статусам", "echarts_timeseries_bar", {"metrics": ["order_amount"],
                "x_axis": "status", "groupby": [], "order_desc": True,
                "y_axis_format": ",.0f"}),
        ]
        charts = []
        for name, kind, options in specs:
            chart = db.session.query(Slice).filter_by(slice_name=name,
                datasource_id=dataset.id, datasource_type="table").first()
            if chart is None:
                chart = Slice(slice_name=name, datasource_id=dataset.id,
                    datasource_type="table", owners=[admin])
                db.session.add(chart)
            chart.viz_type = kind
            chart.description = "Источник dm.orders_daily."
            chart.params = json.dumps({**common, "viz_type": kind, **options}, ensure_ascii=False)
            db.session.flush()
            charts.append(chart)

        # Формируем редактируемое расположение: три KPI и два графика ниже.
        positions = {
            "DASHBOARD_VERSION_KEY": "v2",
            "ROOT_ID": {"id": "ROOT_ID", "type": "ROOT", "children": ["GRID_ID"]},
            "GRID_ID": {"id": "GRID_ID", "type": "GRID", "children": ["ROW-1", "ROW-2"], "parents": ["ROOT_ID"]},
            "HEADER_ID": {"id": "HEADER_ID", "type": "HEADER", "meta": {"text": TITLE}},
        }
        for row, row_charts in [(1, charts[:3]), (2, charts[3:])]:
            row_id = f"ROW-{row}"
            ids = [f"CHART-{c.id}" for c in row_charts]
            positions[row_id] = {"id": row_id, "type": "ROW", "children": ids,
                "parents": ["ROOT_ID", "GRID_ID"], "meta": {"background": "BACKGROUND_TRANSPARENT"}}
            for chart, chart_id in zip(row_charts, ids):
                positions[chart_id] = {"id": chart_id, "type": "CHART", "children": [],
                    "parents": ["ROOT_ID", "GRID_ID", row_id], "meta": {
                        "chartId": chart.id, "sliceName": chart.slice_name,
                        "uuid": str(chart.uuid), "width": 4 if row == 1 else 6,
                        "height": 20 if row == 1 else 46}}
        scope = {"rootPath": ["ROOT_ID"], "excluded": []}
        filters = [
            {"id": "NATIVE_FILTER-status", "name": "Статус", "filterType": "filter_select",
                "targets": [{"datasetId": dataset.id, "column": {"name": "status"}}],
                "scope": scope, "cascadeParentIds": [], "controlValues": {
                    "multiSelect": False, "enableEmptyFilter": False,
                    "defaultToFirstItem": False, "searchAllOptions": False},
                "defaultDataMask": {"extraFormData": {}, "filterState": {}, "ownState": {}},
                "type": "NATIVE_FILTER"},
        ]
        dashboard = db.session.query(Dashboard).filter_by(slug=SLUG).one_or_none()
        if dashboard is None:
            dashboard = Dashboard(dashboard_title=TITLE, slug=SLUG, published=True,
                owners=[admin], created_by=admin)
            db.session.add(dashboard)
        dashboard.slices = charts
        dashboard.position_json = json.dumps(positions, ensure_ascii=False)
        dashboard.json_metadata = json.dumps({
            "native_filter_configuration": filters,
            "color_scheme": "supersetColors",
            "refresh_frequency": 0,
        }, ensure_ascii=False)
        db.session.commit()
        print(f"ГОТОВО: /superset/dashboard/{SLUG}/; dataset={dataset.id}; 5 графиков и фильтр статуса")


if __name__ == "__main__":
    main()
