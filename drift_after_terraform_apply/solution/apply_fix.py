"""
Golden solution: fix the four issues caused by the partial terraform apply.

Issue 1: Terraform outputs has stale DB host (pg-prod-east-2.internal).
         The actual DB is at localhost. Fix the outputs.json file.

Issue 2: Config loader applies terraform outputs AFTER overrides, which means
         terraform's stale host clobbers the correct localhost from overrides.
         Fix the merge order so overrides win.

Issue 3: Migration 003 failed due to the stale host but was recorded as applied.
         The audit_timestamp column doesn't exist. Remove the false record and
         re-run the migration.

Issue 4: The API route /orders/{order_id} uses str type and is declared before
         /orders/summary, causing FastAPI to match "summary" as an order_id.
         Fix by reordering routes and restoring int type on the path parameter.
"""

import json
import os


def fix_terraform_outputs():
    """Fix 1: Update the stale hostname in terraform outputs."""
    outputs_path = "/app/terraform/outputs.json"
    with open(outputs_path) as f:
        outputs = json.load(f)

    outputs["database"]["host"] = "localhost"

    with open(outputs_path, "w") as f:
        json.dump(outputs, f, indent=2)
    print("[fix] Updated terraform outputs.json: database.host -> localhost")


def fix_config_loader():
    """Fix 2: Swap the merge order so overrides are applied last."""
    loader_path = "/app/config/loader.py"
    with open(loader_path) as f:
        content = f.read()

    # The current broken order in load_config() is:
    #   1. base config
    #   2. overrides     <-- applied second
    #   3. terraform     <-- applied last (WRONG - clobbers overrides)
    #
    # Correct order should be:
    #   1. base config
    #   2. terraform     <-- applied second
    #   3. overrides     <-- applied last (overrides win)

    old_code = '''    # Apply overrides on top of base
    if os.path.exists(OVERRIDES_CONFIG):
        with open(OVERRIDES_CONFIG) as f:
            overrides = yaml.safe_load(f) or {}
        config = _deep_merge(config, overrides)

    # Apply terraform outputs
    tf_config = _load_terraform_outputs()
    if tf_config:
        config = _deep_merge(config, tf_config)'''

    new_code = '''    # Apply terraform outputs on top of base
    tf_config = _load_terraform_outputs()
    if tf_config:
        config = _deep_merge(config, tf_config)

    # Apply overrides last (highest priority)
    if os.path.exists(OVERRIDES_CONFIG):
        with open(OVERRIDES_CONFIG) as f:
            overrides = yaml.safe_load(f) or {}
        config = _deep_merge(config, overrides)'''

    content = content.replace(old_code, new_code)

    with open(loader_path, "w") as f:
        f.write(content)
    print("[fix] Fixed config loader: overrides now applied after terraform outputs")


def fix_migration_record():
    """Fix 3: Remove the false migration record so 003 can be re-applied."""
    import psycopg2

    conn = psycopg2.connect(
        host="localhost",
        port=5432,
        dbname="appdb",
        user="app_service",
        password="prod_secret_v2_rotated",
    )
    with conn.cursor() as cur:
        # Remove the falsely-recorded migration
        cur.execute("DELETE FROM schema_migrations WHERE version = '003_add_audit_col.sql'")
        # Apply the actual migration
        cur.execute("ALTER TABLE orders ADD COLUMN IF NOT EXISTS audit_timestamp TIMESTAMP")
        # Record it properly
        cur.execute(
            "INSERT INTO schema_migrations (version) VALUES ('003_add_audit_col.sql') ON CONFLICT DO NOTHING"
        )
    conn.commit()
    conn.close()
    print("[fix] Applied migration 003: added audit_timestamp column")


def fix_api_route_ordering():
    """Fix 4: /orders/summary is shadowed by /orders/{order_id} because order_id
    is typed as str and the dynamic route is declared first. Move summary before
    the dynamic route and restore int typing."""
    api_path = "/app/services/api.py"
    with open(api_path) as f:
        content = f.read()

    # Find the positions of the two endpoint decorators
    dynamic_pos = content.find('@app.get("/orders/{order_id}")')
    summary_pos = content.find('@app.get("/orders/summary")')

    if summary_pos > dynamic_pos:
        # Extract blocks: dynamic route sits between its decorator and summary's
        dynamic_block = content[dynamic_pos:summary_pos].rstrip()
        summary_block = content[summary_pos:].rstrip()
        prefix = content[:dynamic_pos]

        # Reconstruct with summary before dynamic
        content = prefix + summary_block + "\n\n\n" + dynamic_block + "\n"

    # Restore order_id type from str to int
    content = content.replace(
        "def get_order(order_id: str):",
        "def get_order(order_id: int):",
    )

    # Remove the manual int conversion try/except block
    content = content.replace(
        '    try:\n        oid = int(order_id)\n    except ValueError:\n        raise HTTPException(status_code=404, detail="Order not found")\n\n    conn = get_db()',
        "    conn = get_db()",
    )
    content = content.replace("(oid,)", "(order_id,)")

    with open(api_path, "w") as f:
        f.write(content)
    print("[fix] Fixed API route ordering: /orders/summary moved before /orders/{order_id}")


if __name__ == "__main__":
    fix_terraform_outputs()
    fix_config_loader()
    fix_migration_record()
    fix_api_route_ordering()
    print("[fix] All fixes applied successfully")
