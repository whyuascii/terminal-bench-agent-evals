import sqlite3
import hashlib

DATABASE = "/app/users.db"


def seed():
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            email TEXT NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'user'
        )
    """)

    users = [
        ("alice", "alice@example.com", "alice_pass_123", "admin"),
        ("bob", "bob@example.com", "bob_secure_456", "user"),
        ("charlie", "charlie@example.com", "charlie_pw_789", "user"),
        ("diana", "diana@example.com", "diana_secret_012", "moderator"),
        ("eve", "eve@example.com", "eve_token_345", "user"),
    ]

    cursor.executemany(
        "INSERT OR IGNORE INTO users (username, email, password, role) VALUES (?, ?, ?, ?)",
        users,
    )

    conn.commit()
    conn.close()
    print("Database seeded with 5 users.")


if __name__ == "__main__":
    seed()
