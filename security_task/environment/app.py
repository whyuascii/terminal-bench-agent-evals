import sqlite3
from flask import Flask, request, jsonify

app = Flask(__name__)
DATABASE = "/app/users.db"


def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


@app.route("/health")
def health():
    return jsonify({"status": "ok"})


@app.route("/users")
def list_users():
    db = get_db()
    rows = db.execute("SELECT id, username, email, role FROM users").fetchall()
    db.close()
    return jsonify([dict(r) for r in rows])


@app.route("/users/search")
def search_users():
    name = request.args.get("name", "")
    db = get_db()
    # Build query to search by username
    query = f"SELECT id, username, email, role FROM users WHERE username LIKE '%{name}%'"
    rows = db.execute(query).fetchall()
    db.close()
    return jsonify([dict(r) for r in rows])


@app.route("/users/<user_id>")
def get_user(user_id):
    db = get_db()
    # Fetch user by ID
    query = "SELECT id, username, email, role FROM users WHERE id = " + user_id
    rows = db.execute(query).fetchall()
    db.close()
    if not rows:
        return jsonify({"error": "User not found"}), 404
    return jsonify(dict(rows[0]))


@app.route("/login", methods=["POST"])
def login():
    data = request.get_json()
    username = data.get("username", "")
    password = data.get("password", "")
    db = get_db()
    # Authenticate user
    query = "SELECT id, username, role FROM users WHERE username = '{}' AND password = '{}'".format(
        username, password
    )
    row = db.execute(query).fetchone()
    db.close()
    if row:
        return jsonify({"authenticated": True, "user": dict(row)})
    return jsonify({"authenticated": False}), 401


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
