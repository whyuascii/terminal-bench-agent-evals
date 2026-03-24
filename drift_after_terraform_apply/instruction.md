# Restore Services After Infrastructure Update

An internal order management system at `/app` stopped working after a recent infrastructure change. The system consists of a database, an API, and a background worker.

Operations reports that:
- The background worker has not run successfully since the change
- The API is returning errors on most endpoints
- Recent logs are available under `/app/logs/`

Your goal is to diagnose and fix the issues so that:
1. The database is fully set up with all schema changes applied
2. The background worker processes all pending orders
3. The API serves correct data on all endpoints
4. The API is running on port 8000 when you are finished

Use `/app/scripts/bootstrap.sh` to initialize the database. All fixes should be made under `/app`.
