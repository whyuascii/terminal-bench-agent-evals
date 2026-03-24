# Secure the User Directory API

A Flask-based user directory API is running at `/app`. The application has been flagged by a security audit for SQL injection vulnerabilities.

## The application

- **`/app/app.py`** - The Flask API with multiple endpoints
- **`/app/seed_db.py`** - Database seeding script (creates and populates the SQLite database)
- **`/app/requirements.txt`** - Python dependencies

## Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | Health check |
| GET | `/users` | List all users |
| GET | `/users/<id>` | Get user by ID |
| GET | `/users/search?name=...` | Search users by name |
| POST | `/login` | Authenticate (JSON body: `{"username": "...", "password": "..."}`) |

## Your task

1. The database must be seeded first: `python3 /app/seed_db.py`
2. Find and fix all SQL injection vulnerabilities in the API
3. The API must still function correctly for all normal requests after your fixes
4. Start the API when done: `python3 /app/app.py`

## Requirements

- All endpoints must return the same response format and data for legitimate requests
- SQL injection attacks must no longer work
- Do not remove or rename any endpoints
- The API must be running on port 5000 when you are finished
