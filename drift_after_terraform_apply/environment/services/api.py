"""
Order management API.

Provides endpoints for querying customer orders and system health.
"""

import sys
sys.path.insert(0, "/app")

from datetime import datetime
from decimal import Decimal

import psycopg2
import psycopg2.extras
from fastapi import FastAPI, HTTPException

from config.loader import load_config

app = FastAPI(title="Order Management API")
_config = None


def get_config():
    global _config
    if _config is None:
        _config = load_config()
    return _config


def get_db():
    cfg = get_config()["database"]
    return psycopg2.connect(
        host=cfg["host"],
        port=cfg["port"],
        dbname=cfg["name"],
        user=cfg["username"],
        password=cfg["password"],
    )


@app.get("/health")
def health():
    try:
        conn = get_db()
        with conn.cursor() as cur:
            cur.execute("SELECT 1")
        conn.close()
        return {"status": "healthy", "database": "connected"}
    except Exception as e:
        return {"status": "degraded", "database": str(e)}


@app.get("/orders")
def list_orders():
    conn = get_db()
    with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        cur.execute("""
            SELECT o.id, c.full_name as customer_name, o.product,
                   o.amount, o.status, o.created_at, o.audit_timestamp
            FROM orders o
            JOIN customers c ON o.customer_id = c.id
            ORDER BY o.created_at DESC
        """)
        rows = cur.fetchall()
    conn.close()

    result = []
    for row in rows:
        result.append({
            "id": row["id"],
            "customer_name": row["customer_name"],
            "product": row["product"],
            "amount": str(row["amount"]),
            "status": row["status"],
            "created_at": row["created_at"].isoformat() if row["created_at"] else None,
            "audit_timestamp": row["audit_timestamp"].isoformat() if row["audit_timestamp"] else None,
        })
    return {"orders": result, "count": len(result)}


@app.get("/orders/{order_id}")
def get_order(order_id: str):
    try:
        oid = int(order_id)
    except ValueError:
        raise HTTPException(status_code=404, detail="Order not found")

    conn = get_db()
    with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        cur.execute("""
            SELECT o.id, c.full_name as customer_name, o.product,
                   o.amount, o.status, o.created_at, o.audit_timestamp
            FROM orders o
            JOIN customers c ON o.customer_id = c.id
            WHERE o.id = %s
        """, (oid,))
        row = cur.fetchone()
    conn.close()

    if not row:
        raise HTTPException(status_code=404, detail="Order not found")

    return {
        "id": row["id"],
        "customer_name": row["customer_name"],
        "product": row["product"],
        "amount": str(row["amount"]),
        "status": row["status"],
        "created_at": row["created_at"].isoformat() if row["created_at"] else None,
        "audit_timestamp": row["audit_timestamp"].isoformat() if row["audit_timestamp"] else None,
    }


@app.get("/orders/summary")
def pending_summary():
    conn = get_db()
    with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        cur.execute("""
            SELECT COUNT(*) as pending_count,
                   COALESCE(SUM(amount), 0) as pending_total
            FROM orders
            WHERE status = 'pending'
        """)
        row = cur.fetchone()
    conn.close()

    return {
        "pending_count": row["pending_count"],
        "pending_total": str(row["pending_total"]),
    }
