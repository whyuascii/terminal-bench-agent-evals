"""
Golden solution: replace all vulnerable SQL queries with parameterized versions.
"""

import re

with open("/app/app.py", "r") as f:
    content = f.read()

# Fix 1: search_users - f-string SQL injection
# Replace the f-string query with a parameterized query
content = content.replace(
    """    query = f"SELECT id, username, email, role FROM users WHERE username LIKE '%{name}%'"
    rows = db.execute(query).fetchall()""",
    """    query = "SELECT id, username, email, role FROM users WHERE username LIKE ?"
    rows = db.execute(query, (f"%{name}%",)).fetchall()""",
)

# Fix 2: get_user - string concatenation SQL injection
# Replace the concatenation with a parameterized query
content = content.replace(
    """    query = "SELECT id, username, email, role FROM users WHERE id = " + user_id
    rows = db.execute(query).fetchall()""",
    """    query = "SELECT id, username, email, role FROM users WHERE id = ?"
    rows = db.execute(query, (user_id,)).fetchall()""",
)

# Fix 3: login - .format() SQL injection
# Replace the format string with a parameterized query
content = content.replace(
    """    query = "SELECT id, username, role FROM users WHERE username = '{}' AND password = '{}'".format(
        username, password
    )
    row = db.execute(query).fetchone()""",
    """    query = "SELECT id, username, role FROM users WHERE username = ? AND password = ?"
    row = db.execute(query, (username, password)).fetchone()""",
)

with open("/app/app.py", "w") as f:
    f.write(content)

print("Applied SQL injection fixes to app.py")
