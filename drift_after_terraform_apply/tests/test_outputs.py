"""
Verification tests for the drift_after_terraform_apply task.

Tests cover:
  - Database connectivity and schema correctness
  - Migration state integrity
  - Worker functionality (pending orders processed)
  - API functionality (all endpoints return correct data)
"""

import json
import subprocess
import time
import urllib.error
import urllib.request

import psycopg2
import psycopg2.extras


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

DB_CONFIG = {
    "host": "localhost",
    "port": 5432,
    "dbname": "appdb",
    "user": "app_service",
    "password": "prod_secret_v2_rotated",
}

API_BASE = "http://localhost:8000"


def get_db():
    return psycopg2.connect(**DB_CONFIG)


def api_get(path, retries=3):
    """GET request to the API with retries."""
    for attempt in range(retries):
        try:
            req = urllib.request.Request(f"{API_BASE}{path}")
            with urllib.request.urlopen(req, timeout=5) as resp:
                return resp.status, json.loads(resp.read())
        except urllib.error.HTTPError as e:
            body = e.read()
            return e.code, json.loads(body) if body else {}
        except Exception:
            if attempt < retries - 1:
                time.sleep(2)
            else:
                raise


# ---------------------------------------------------------------------------
# Database connectivity tests
# ---------------------------------------------------------------------------


def test_database_connection():
    """Verify we can connect to the database with the expected credentials."""
    conn = get_db()
    with conn.cursor() as cur:
        cur.execute("SELECT 1")
        assert cur.fetchone()[0] == 1
    conn.close()


def test_schema_has_audit_column():
    """Verify the audit_timestamp column exists on the orders table."""
    conn = get_db()
    with conn.cursor() as cur:
        cur.execute("""
            SELECT column_name FROM information_schema.columns
            WHERE table_name = 'orders' AND column_name = 'audit_timestamp'
        """)
        result = cur.fetchone()
    conn.close()
    assert result is not None, (
        "Column 'audit_timestamp' does not exist on 'orders' table. "
        "Migration 003 may not have been applied."
    )


def test_migration_003_genuinely_applied():
    """Verify migration 003 is recorded AND the column actually exists."""
    conn = get_db()
    with conn.cursor() as cur:
        # Check migration is recorded
        cur.execute(
            "SELECT version FROM schema_migrations WHERE version = '003_add_audit_col.sql'"
        )
        recorded = cur.fetchone()
        assert recorded is not None, "Migration 003 is not recorded in schema_migrations"

        # Check the column actually exists (not just recorded)
        cur.execute("""
            SELECT data_type FROM information_schema.columns
            WHERE table_name = 'orders' AND column_name = 'audit_timestamp'
        """)
        col = cur.fetchone()
        assert col is not None, (
            "Migration 003 is recorded as applied but audit_timestamp column "
            "does not exist - migration was falsely recorded"
        )
    conn.close()


def test_all_migrations_recorded():
    """Verify all 3 migrations are recorded in schema_migrations."""
    conn = get_db()
    with conn.cursor() as cur:
        cur.execute("SELECT version FROM schema_migrations ORDER BY version")
        versions = [row[0] for row in cur.fetchall()]
    conn.close()
    expected = ["001_initial.sql", "002_add_index.sql", "003_add_audit_col.sql"]
    assert versions == expected, (
        f"Expected migrations {expected}, got {versions}"
    )


def test_all_required_tables_exist():
    """Verify all required database tables were created by migrations."""
    conn = get_db()
    with conn.cursor() as cur:
        cur.execute("""
            SELECT table_name FROM information_schema.tables
            WHERE table_schema = 'public' AND table_type = 'BASE TABLE'
            ORDER BY table_name
        """)
        tables = [row[0] for row in cur.fetchall()]
    conn.close()
    for required in ["customers", "orders", "schema_migrations"]:
        assert required in tables, (
            f"Required table '{required}' not found. Existing tables: {tables}"
        )


# ---------------------------------------------------------------------------
# Worker tests - pending orders must be processed
# ---------------------------------------------------------------------------


def test_no_pending_orders_remain():
    """Verify the worker processed all pending orders."""
    conn = get_db()
    with conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM orders WHERE status = 'pending'")
        count = cur.fetchone()[0]
    conn.close()
    assert count == 0, (
        f"Found {count} orders still in 'pending' status. "
        "Worker should have processed all pending orders."
    )


def test_processing_orders_have_audit_timestamp():
    """Verify processed orders have an audit_timestamp set."""
    conn = get_db()
    with conn.cursor() as cur:
        cur.execute("""
            SELECT id, audit_timestamp FROM orders
            WHERE status = 'processing'
        """)
        rows = cur.fetchall()
    conn.close()
    assert len(rows) > 0, "No orders in 'processing' status found"
    for order_id, audit_ts in rows:
        assert audit_ts is not None, (
            f"Order {order_id} is 'processing' but has no audit_timestamp"
        )


def test_correct_number_of_processed_orders():
    """Verify exactly 4 orders were moved from pending to processing."""
    conn = get_db()
    with conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM orders WHERE status = 'processing'")
        count = cur.fetchone()[0]
    conn.close()
    assert count == 4, (
        f"Expected 4 orders in 'processing' status (orders 4,5,6,8), got {count}"
    )


def test_non_pending_orders_unchanged():
    """Verify orders that were not pending were not modified by the worker."""
    conn = get_db()
    with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        cur.execute("""
            SELECT id, status FROM orders
            WHERE id IN (1, 2, 3, 7)
            ORDER BY id
        """)
        rows = cur.fetchall()
    conn.close()
    expected = {1: "completed", 2: "completed", 3: "shipped", 7: "cancelled"}
    for row in rows:
        assert row["status"] == expected[row["id"]], (
            f"Order {row['id']} has status '{row['status']}', "
            f"expected '{expected[row['id']]}'. "
            "Worker may have incorrectly modified non-pending orders."
        )


def test_total_order_count():
    """Verify all 8 seeded orders exist in the database."""
    conn = get_db()
    with conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM orders")
        count = cur.fetchone()[0]
    conn.close()
    assert count == 8, f"Expected 8 total orders, got {count}"


# ---------------------------------------------------------------------------
# API tests - all endpoints must work correctly
# ---------------------------------------------------------------------------


def test_api_health():
    """Verify the API health endpoint returns healthy status."""
    status, body = api_get("/health")
    assert status == 200, f"Health endpoint returned {status}"
    assert body["status"] == "healthy", f"Health status is {body['status']}, expected 'healthy'"
    assert body["database"] == "connected", f"Database status: {body['database']}"


def test_api_list_orders():
    """Verify the API returns all 8 orders."""
    status, body = api_get("/orders")
    assert status == 200, f"GET /orders returned {status}"
    assert body["count"] == 8, f"Expected 8 orders, got {body['count']}"


def test_api_list_orders_has_audit_field():
    """Verify order responses include the audit_timestamp field."""
    status, body = api_get("/orders")
    assert status == 200
    for order in body["orders"]:
        assert "audit_timestamp" in order, (
            f"Order {order['id']} missing audit_timestamp field"
        )


def test_api_get_single_order():
    """Verify getting a specific order by ID works."""
    status, body = api_get("/orders/1")
    assert status == 200, f"GET /orders/1 returned {status}"
    assert body["id"] == 1
    assert body["customer_name"] == "Alice Johnson"
    assert body["product"] == "Widget Pro"
    assert body["amount"] == "149.99"


def test_api_get_multiple_orders_by_id():
    """Verify retrieving different orders by ID returns correct data."""
    # Order 3: Bob Smith, shipped
    status, body = api_get("/orders/3")
    assert status == 200, f"GET /orders/3 returned {status}"
    assert body["id"] == 3
    assert body["customer_name"] == "Bob Smith"
    assert body["product"] == "Widget Pro"
    assert body["status"] == "shipped"

    # Order 6: Diana Chen, was pending, now processing
    status, body = api_get("/orders/6")
    assert status == 200, f"GET /orders/6 returned {status}"
    assert body["id"] == 6
    assert body["customer_name"] == "Diana Chen"
    assert body["product"] == "Widget Basic"
    assert body["status"] == "processing"


def test_api_order_not_found():
    """Verify 404 for non-existent order."""
    status, body = api_get("/orders/999")
    assert status == 404, f"Expected 404 for non-existent order, got {status}"


def test_api_orders_status_distribution():
    """Verify the API returns correct status counts across all orders."""
    status, body = api_get("/orders")
    assert status == 200
    statuses = {}
    for order in body["orders"]:
        statuses[order["status"]] = statuses.get(order["status"], 0) + 1
    assert statuses.get("completed", 0) == 2, (
        f"Expected 2 completed orders, got {statuses.get('completed', 0)}"
    )
    assert statuses.get("shipped", 0) == 1, (
        f"Expected 1 shipped order, got {statuses.get('shipped', 0)}"
    )
    assert statuses.get("processing", 0) == 4, (
        f"Expected 4 processing orders, got {statuses.get('processing', 0)}"
    )
    assert statuses.get("cancelled", 0) == 1, (
        f"Expected 1 cancelled order, got {statuses.get('cancelled', 0)}"
    )
    assert statuses.get("pending", 0) == 0, (
        f"Expected 0 pending orders, got {statuses.get('pending', 0)}"
    )


def test_api_pending_summary():
    """Verify pending summary reflects that all pending orders are processed."""
    status, body = api_get("/orders/summary")
    assert status == 200, f"GET /orders/summary returned {status}"
    assert body["pending_count"] == 0, (
        f"Expected 0 pending orders in summary, got {body['pending_count']}"
    )


def test_api_summary_total_is_zero():
    """Verify pending summary total is zero when no orders are pending."""
    status, body = api_get("/orders/summary")
    assert status == 200
    total = float(body["pending_total"])
    assert total == 0.0, (
        f"Expected pending_total 0.0, got {total}"
    )


# ---------------------------------------------------------------------------
# Config integrity test
# ---------------------------------------------------------------------------


def test_config_resolves_to_localhost():
    """Verify the config system resolves database host to localhost."""
    import sys
    sys.path.insert(0, "/app")
    from config.loader import load_config

    config = load_config()
    assert config["database"]["host"] == "localhost", (
        f"Config database.host is '{config['database']['host']}', expected 'localhost'. "
        "The config loader may still be using the stale terraform output."
    )
