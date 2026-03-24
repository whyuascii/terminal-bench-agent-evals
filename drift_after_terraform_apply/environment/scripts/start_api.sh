#!/bin/bash
# Start the API server
cd /app
exec uvicorn services.api:app --host 0.0.0.0 --port 8000
