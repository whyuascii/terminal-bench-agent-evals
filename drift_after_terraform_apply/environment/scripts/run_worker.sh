#!/bin/bash
# Run the background worker
cd /app
exec python3 /app/services/worker.py
