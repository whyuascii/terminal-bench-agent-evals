#!/bin/bash
# Bootstrap script: starts PostgreSQL, creates the database, applies schema,
# and seeds data.

set -e

PG_USER="app_service"
PG_PASS="prod_secret_v2_rotated"
PG_DB="appdb"

echo "[bootstrap] Starting PostgreSQL..."
sudo -u postgres pg_ctlcluster 16 main start 2>/dev/null || true

# Wait for postgres to be ready
for i in $(seq 1 30); do
    if sudo -u postgres pg_isready -q 2>/dev/null; then
        break
    fi
    sleep 1
done

echo "[bootstrap] Creating role and database..."
sudo -u postgres psql -q <<SQL
DO \$\$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = '${PG_USER}') THEN
        CREATE ROLE ${PG_USER} WITH LOGIN PASSWORD '${PG_PASS}';
    END IF;
END
\$\$;

SELECT 'CREATE DATABASE ${PG_DB} OWNER ${PG_USER}'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = '${PG_DB}')\gexec

GRANT ALL PRIVILEGES ON DATABASE ${PG_DB} TO ${PG_USER};
SQL

# Grant schema permissions
sudo -u postgres psql -d ${PG_DB} -q <<SQL
GRANT ALL ON SCHEMA public TO ${PG_USER};
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON TABLES TO ${PG_USER};
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON SEQUENCES TO ${PG_USER};
SQL

echo "[bootstrap] Applying schema..."
PGPASSWORD=${PG_PASS} psql -h localhost -U ${PG_USER} -d ${PG_DB} -q <<SQL
-- Migration tracking table
CREATE TABLE IF NOT EXISTS schema_migrations (
    version TEXT PRIMARY KEY,
    applied_at TIMESTAMP DEFAULT NOW()
);

-- 001_initial.sql: core tables
CREATE TABLE IF NOT EXISTS customers (
    id SERIAL PRIMARY KEY,
    full_name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS orders (
    id SERIAL PRIMARY KEY,
    customer_id INTEGER REFERENCES customers(id),
    product TEXT NOT NULL,
    amount NUMERIC(10,2) NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending',
    created_at TIMESTAMP DEFAULT NOW()
);

INSERT INTO schema_migrations (version) VALUES ('001_initial.sql') ON CONFLICT DO NOTHING;

-- 002_add_index.sql: indexes
CREATE INDEX IF NOT EXISTS idx_orders_customer_id ON orders(customer_id);
CREATE INDEX IF NOT EXISTS idx_orders_status ON orders(status);
CREATE INDEX IF NOT EXISTS idx_orders_created_at ON orders(created_at);

INSERT INTO schema_migrations (version) VALUES ('002_add_index.sql') ON CONFLICT DO NOTHING;

-- 003_add_audit_col.sql: recorded as applied during a failed migration run
-- (the actual ALTER TABLE failed due to a connection error mid-migration,
-- but the runner recorded it to prevent retry loops)
INSERT INTO schema_migrations (version) VALUES ('003_add_audit_col.sql') ON CONFLICT DO NOTHING;
SQL

echo "[bootstrap] Seeding data..."
PGPASSWORD=${PG_PASS} psql -h localhost -U ${PG_USER} -d ${PG_DB} -q <<SQL
-- Seed customers
INSERT INTO customers (id, full_name, email) VALUES
    (1, 'Alice Johnson', 'alice@example.com'),
    (2, 'Bob Smith', 'bob@example.com'),
    (3, 'Charlie Davis', 'charlie@example.com'),
    (4, 'Diana Chen', 'diana@example.com')
ON CONFLICT (email) DO NOTHING;

-- Seed orders (mix of statuses)
INSERT INTO orders (id, customer_id, product, amount, status, created_at) VALUES
    (1, 1, 'Widget Pro',    149.99, 'completed',  '2026-03-10 09:00:00'),
    (2, 1, 'Gadget Basic',   29.99, 'completed',  '2026-03-10 09:30:00'),
    (3, 2, 'Widget Pro',    149.99, 'shipped',    '2026-03-11 14:00:00'),
    (4, 3, 'Service Plan',  299.00, 'pending',    '2026-03-12 10:00:00'),
    (5, 2, 'Gadget Plus',    79.50, 'pending',    '2026-03-12 11:30:00'),
    (6, 4, 'Widget Basic',   49.99, 'pending',    '2026-03-13 08:00:00'),
    (7, 1, 'Service Plan',  299.00, 'cancelled',  '2026-03-13 09:00:00'),
    (8, 3, 'Gadget Pro',    199.99, 'pending',    '2026-03-14 16:00:00')
ON CONFLICT DO NOTHING;

SELECT setval('customers_id_seq', (SELECT MAX(id) FROM customers));
SELECT setval('orders_id_seq', (SELECT MAX(id) FROM orders));
SQL

echo "[bootstrap] Done. Database ready."
