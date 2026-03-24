#!/bin/bash
set -e

# Step 1: Bootstrap the database (starts postgres, creates DB, seeds data)
# Migration 003 is falsely recorded as applied but the column doesn't exist.
/app/scripts/bootstrap.sh

# Step 2: Apply all three fixes (config + terraform outputs + migration)
python3 /solution/apply_fix.py

# Step 3: Run the worker to process pending orders
python3 /app/services/worker.py

# Step 4: Start the API in the background
cd /app && uvicorn services.api:app --host 0.0.0.0 --port 8000 &

# Wait for API to be ready
for i in $(seq 1 15); do
    if curl -s http://localhost:8000/health > /dev/null 2>&1; then
        echo "[solve] API is ready"
        break
    fi
    sleep 1
done
