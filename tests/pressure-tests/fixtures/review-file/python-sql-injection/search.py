# app/reports.py
from flask import Blueprint, request, jsonify
from .db import get_conn

bp = Blueprint("reports", __name__)


# Return rows from the `orders` table ordered by a caller-chosen column
# and filtered by a status string. ORDER BY cannot be parameterized in
# most drivers, so the author chose to interpolate the column name.
# `status` is bound via a placeholder, but `sort` is interpolated with
# an f-string before the driver sees the query — any authenticated
# request with a crafted `sort` param alters the parse tree.
@bp.get("/reports/orders")
def list_orders():
    status = request.args.get("status", "open")
    sort = request.args.get("sort", "created_at")
    sql = f"SELECT id, total, status FROM orders WHERE status = %s ORDER BY {sort} DESC"
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute(sql, (status,))
        return jsonify(cur.fetchall())
