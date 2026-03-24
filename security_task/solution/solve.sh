#!/bin/bash

# Seed the database
python3 /app/seed_db.py

# Write the fixed app.py with parameterized queries
python3 /solution/apply_fix.py

# Start the API in the background
python3 /app/app.py &

# Wait for the server to be ready
sleep 2
