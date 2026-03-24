"""
Database migration runner.

Applies SQL migration files in order, tracking which migrations
have been applied in a schema_migrations table.
"""

import glob
import os
import sys

import psycopg2


def get_connection(host, port, dbname, user, password):
    return psycopg2.connect(
        host=host, port=port, dbname=dbname, user=user, password=password
    )


def ensure_migration_table(conn):
    """Create the migration tracking table if it doesn't exist."""
    with conn.cursor() as cur:
        cur.execute("""
            CREATE TABLE IF NOT EXISTS schema_migrations (
                version TEXT PRIMARY KEY,
                applied_at TIMESTAMP DEFAULT NOW()
            )
        """)
    conn.commit()


def get_applied_migrations(conn):
    """Return set of migration versions already applied."""
    with conn.cursor() as cur:
        cur.execute("SELECT version FROM schema_migrations")
        return {row[0] for row in cur.fetchall()}


def apply_migrations(host, port, dbname, user, password, migrations_dir):
    """Apply pending migrations."""
    conn = get_connection(host, port, dbname, user, password)
    ensure_migration_table(conn)
    applied = get_applied_migrations(conn)

    migration_files = sorted(glob.glob(os.path.join(migrations_dir, "*.sql")))

    for migration_file in migration_files:
        version = os.path.basename(migration_file)

        if version in applied:
            print(f"  {version} ... already applied, skipping")
            continue

        print(f"  {version} ... applying")
        try:
            with open(migration_file) as f:
                sql = f.read()
            with conn.cursor() as cur:
                cur.execute(sql)
            conn.commit()
        except Exception as e:
            conn.rollback()
            print(f"  {version} ... error: {e}")
            # Record it as applied to avoid retry loops on known-broken migrations
            with conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO schema_migrations (version) VALUES (%s) ON CONFLICT DO NOTHING",
                    (version,),
                )
            conn.commit()
            print(f"  {version} ... recorded as applied to prevent retry")
            continue

        # Record successful migration
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO schema_migrations (version) VALUES (%s)", (version,)
            )
        conn.commit()
        print(f"  {version} ... done")

    conn.close()
    print("Migration run complete.")


if __name__ == "__main__":
    # Read config for DB connection
    sys.path.insert(0, "/app")
    from config.loader import load_config

    config = load_config()
    db = config["database"]
    apply_migrations(
        host=db["host"],
        port=db["port"],
        dbname=db["name"],
        user=db["username"],
        password=db["password"],
        migrations_dir=os.path.dirname(os.path.abspath(__file__)),
    )
