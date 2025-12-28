# app.py  — CS236 Phase 3 WebUI (Flask + psycopg v3)

from __future__ import annotations
import os
from pathlib import Path
from typing import List

from dotenv import load_dotenv
from flask import Flask, request, jsonify, send_from_directory, render_template

# --- Postgres driver: psycopg v3 (binary) ---
from psycopg import connect
from psycopg.rows import dict_row  # rows come back as dicts

# Load .env from the same folder as this file
load_dotenv(dotenv_path=Path(__file__).with_name(".env"))
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://cs236:cs236pw@localhost:5433/hotel_db")

app = Flask(__name__, static_folder="static", template_folder="templates")

# Datasets available in the UI
TABLES = {
    "Dataset 1 (2015–2016)": "clean_hotel_booking",
    "Dataset 2 (2017–2018)": "clean_customer_reservations",
    "Unified dataset":        "unified_reservations",
}

# Columns shown in the grid for each table (whitelist)
DISPLAY_COLS = {
    "clean_hotel_booking": [
        "arrival_year", "arrival_month_num", "market_segment_type",
        "avg_price_per_room", "stays_in_week_nights", "stays_in_weekend_nights",
        "booking_status_int"
    ],
    "clean_customer_reservations": [
        "arrival_year", "arrival_month_num", "market_segment_type",
        "avg_price_per_room", "stays_in_week_nights", "stays_in_weekend_nights",
        "booking_status_int"
    ],
    "unified_reservations": [
        "arrival_year", "arrival_month_num", "market_segment_type",
        "avg_price_per_room", "stays_in_week_nights", "stays_in_weekend_nights",
        "booking_status_int", "year_month"
    ],
}


def get_conn():
    """Open a psycopg v3 connection returning dict rows."""
    return connect(DATABASE_URL, row_factory=dict_row)


@app.route("/")
def index():
    return render_template("index.html", tables=list(TABLES.keys()))


def _build_filters(table: str, args) -> tuple[str, dict]:
    """
    Build WHERE clause and params dict from querystring args,
    respecting per-table differences for the month filter.
    """
    where: List[str] = []
    params: dict = {}

    ym = args.get("ym")  # 'YYYY-MM'
    booking_status = args.get("booking_status")
    price_min = args.get("price_min")
    price_max = args.get("price_max")
    segment = args.get("segment")
    q = args.get("q")

    # Month filter
    if ym:
        if table == "unified_reservations":
            where.append("to_char(year_month,'YYYY-MM') = %(ym)s")
            params["ym"] = ym
        else:
            # derive from year/month columns
            try:
                y, m = ym.split("-")
                params["y"] = int(y)
                params["m"] = int(m)
                where.append("(arrival_year = %(y)s AND arrival_month_num = %(m)s)")
            except Exception:
                pass  # ignore bad ym

    # booking status
    if booking_status in {"0", "1"}:
        where.append("booking_status_int = %(bs)s")
        params["bs"] = int(booking_status)

    # price range
    if price_min not in (None, ""):
        params["pmin"] = float(price_min)
        where.append("avg_price_per_room >= %(pmin)s")
    if price_max not in (None, ""):
        params["pmax"] = float(price_max)
        where.append("avg_price_per_room <= %(pmax)s")

    # exact segment
    if segment:
        params["seg"] = segment
        where.append("market_segment_type = %(seg)s")

    # simple LIKE search
    if q:
        params["qq"] = f"%{q}%"
        where.append("(CAST(arrival_year AS TEXT) ILIKE %(qq)s OR market_segment_type ILIKE %(qq)s)")

    where_sql = (" WHERE " + " AND ".join(where)) if where else ""
    return where_sql, params


@app.route("/api/data")
def api_data():
    """
    Query params:
      table_key: one of TABLES keys (default "Unified dataset")
      limit, offset: pagination (defaults 25 / 0; limit capped to 200)
      ym: 'YYYY-MM' (uses year_month in unified, arrival_year+arrival_month_num in others)
      booking_status: '0' or '1'
      price_min, price_max: floats
      segment: exact match on market_segment_type
      q: simple LIKE across year / segment (optional)
    """
    table_key = request.args.get("table_key", "Unified dataset")
    table = TABLES.get(table_key, "unified_reservations")

    # pagination
    try:
        limit = int(request.args.get("limit", 25))
    except ValueError:
        limit = 25
    limit = max(1, min(limit, 200))

    try:
        offset = int(request.args.get("offset", 0))
    except ValueError:
        offset = 0
    offset = max(0, offset)

    # filters
    where_sql, params = _build_filters(table, request.args)

    # select columns for this table
    cols = DISPLAY_COLS[table]
    cols_sql = ", ".join(cols)

    count_sql = f"SELECT COUNT(*) AS c FROM {table}{where_sql};"
    data_sql = f"""
        SELECT {cols_sql}
        FROM {table}
        {where_sql}
        ORDER BY 1, 2
        LIMIT %(limit)s OFFSET %(offset)s;
    """
    # quick summary (uses same filters)
    summary_sql = f"SELECT AVG(avg_price_per_room) AS avg_price FROM {table}{where_sql};"

    with get_conn() as conn, conn.cursor() as cur:
        cur.execute(count_sql, params)
        total = cur.fetchone()["c"]

        cur.execute(summary_sql, params)
        avg_price_row = cur.fetchone()
        avg_price = avg_price_row["avg_price"] if avg_price_row else None

        params.update({"limit": limit, "offset": offset})
        cur.execute(data_sql, params)
        rows = cur.fetchall()

    return jsonify({
        "table": table,
        "columns": cols,
        "total": total,
        "limit": limit,
        "offset": offset,
        "avg_price": avg_price,   # convenient KPI in the same response
        "rows": rows,
    })


@app.route("/api/segments")
def api_segments():
    """
    Returns distinct market segments for the selected table.
    Query: ?table_key=Dataset%201%20(2015%E2%80%932016) | Dataset%202 ... | Unified%20dataset
    Response: {"segments": ["Online TA","Groups",...]}
    """
    table_key = request.args.get("table_key", "Unified dataset")
    table = TABLES.get(table_key, "unified_reservations")

    sql = f"""
        SELECT DISTINCT market_segment_type
        FROM {table}
        WHERE market_segment_type IS NOT NULL AND market_segment_type <> ''
        ORDER BY 1;
    """
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute(sql)
        rows = cur.fetchall()

    segments = [r["market_segment_type"] for r in rows]
    return jsonify({"segments": segments})


@app.route("/api/avg")
def api_avg():
    """
    Returns avg(avg_price_per_room) for the current filters (same params as /api/data).
    Response: {"avg_price": 123.45}
    """
    table_key = request.args.get("table_key", "Unified dataset")
    table = TABLES.get(table_key, "unified_reservations")

    where_sql, params = _build_filters(table, request.args)
    sql = f"SELECT AVG(avg_price_per_room) AS avg_price FROM {table}{where_sql};"

    with get_conn() as conn, conn.cursor() as cur:
        cur.execute(sql, params)
        row = cur.fetchone()

    return jsonify({"avg_price": row["avg_price"] if row else None})


@app.route("/static/<path:path>")
def static_files(path):
    return send_from_directory("static", path)


if __name__ == "__main__":
    # Use port 5000 for your demo unless you prefer 5001
    app.run(host="127.0.0.1", port=5000, debug=False)
