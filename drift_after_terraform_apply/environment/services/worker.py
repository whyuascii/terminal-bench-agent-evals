"""
Background order processing worker.

Processes pending orders by marking them as 'processing' and recording
an audit timestamp for compliance tracking.
"""

import sys
sys.path.insert(0, "/app")

import logging
from datetime import datetime

import psycopg2

from config.loader import load_config

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler("/app/logs/worker.log"),
        logging.StreamHandler(),
    ],
)
logger = logging.getLogger(__name__)


def get_db():
    config = load_config()
    cfg = config["database"]
    logger.info(f"Connecting to database at {cfg['host']}:{cfg['port']}/{cfg['name']}")
    return psycopg2.connect(
        host=cfg["host"],
        port=cfg["port"],
        dbname=cfg["name"],
        user=cfg["username"],
        password=cfg["password"],
    )


def process_pending_orders():
    """Process all pending orders: mark as processing and set audit timestamp."""
    logger.info("Starting order processing run")

    try:
        conn = get_db()
    except Exception as e:
        logger.error(f"Database connection failed: {e}")
        raise

    try:
        with conn.cursor() as cur:
            # Find pending orders
            cur.execute("SELECT id, product, amount FROM orders WHERE status = 'pending'")
            pending = cur.fetchall()

            if not pending:
                logger.info("No pending orders to process")
                conn.close()
                return 0

            logger.info(f"Found {len(pending)} pending orders to process")

            # Process each order: update status and record audit timestamp
            for order_id, product, amount in pending:
                cur.execute(
                    """
                    UPDATE orders
                    SET status = 'processing',
                        audit_timestamp = %s
                    WHERE id = %s AND status = 'pending'
                    """,
                    (datetime.utcnow(), order_id),
                )
                logger.info(f"Processed order {order_id}: {product} (${amount})")

            conn.commit()
            logger.info(f"Successfully processed {len(pending)} orders")
            conn.close()
            return len(pending)

    except Exception as e:
        conn.rollback()
        conn.close()
        logger.error(f"Order processing failed: {e}")
        raise


if __name__ == "__main__":
    try:
        count = process_pending_orders()
        logger.info(f"Worker completed. Processed {count} orders.")
    except Exception as e:
        logger.error(f"Worker failed: {e}")
        sys.exit(1)
