"""
Security task tests.

Verifies:
1. Normal API functionality still works (didn't break anything)
2. SQL injection payloads are blocked (actually fixed the vulns)

The API must be running on port 5000.
"""

import json
import subprocess
import time
import urllib.request
import urllib.parse
import urllib.error


BASE_URL = "http://localhost:5000"


def http_get(path):
    """Helper to make GET requests."""
    try:
        req = urllib.request.Request(f"{BASE_URL}{path}")
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.status, json.loads(resp.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())
    except Exception as e:
        return None, str(e)


def http_post_json(path, data):
    """Helper to make POST requests with JSON body."""
    try:
        body = json.dumps(data).encode("utf-8")
        req = urllib.request.Request(
            f"{BASE_URL}{path}",
            data=body,
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.status, json.loads(resp.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())
    except Exception as e:
        return None, str(e)


# ============================================================
# FUNCTIONAL TESTS - Normal operations must still work
# ============================================================


def test_health_endpoint():
    """Health check should return 200."""
    status, body = http_get("/health")
    assert status == 200, f"Health check failed: {status} {body}"
    assert body["status"] == "ok"


def test_list_users():
    """Listing all users should return 5 users."""
    status, body = http_get("/users")
    assert status == 200, f"List users failed: {status} {body}"
    assert len(body) == 5, f"Expected 5 users, got {len(body)}"
    # Verify no passwords are leaked in list response
    for user in body:
        assert "password" not in user, "Password field should not be in response"


def test_get_user_by_id():
    """Getting a user by valid ID should return that user."""
    status, body = http_get("/users/1")
    assert status == 200, f"Get user failed: {status} {body}"
    assert body["username"] == "alice"
    assert body["email"] == "alice@example.com"
    assert "password" not in body, "Password field should not be in response"


def test_get_user_not_found():
    """Getting a non-existent user should return 404."""
    status, body = http_get("/users/999")
    assert status == 404, f"Expected 404, got {status}"


def test_search_users():
    """Searching for a user by name should return matching results."""
    status, body = http_get("/users/search?name=alice")
    assert status == 200, f"Search failed: {status} {body}"
    assert len(body) == 1, f"Expected 1 result, got {len(body)}"
    assert body[0]["username"] == "alice"


def test_search_partial_match():
    """Search should support partial matching."""
    status, body = http_get("/users/search?name=a")
    assert status == 200, f"Search failed: {status} {body}"
    usernames = [u["username"] for u in body]
    assert "alice" in usernames, f"Expected alice in results: {usernames}"
    assert "charlie" in usernames, f"Expected charlie in results: {usernames}"
    assert "diana" in usernames, f"Expected diana in results: {usernames}"


def test_login_valid():
    """Login with correct credentials should succeed."""
    status, body = http_post_json("/login", {"username": "alice", "password": "alice_pass_123"})
    assert status == 200, f"Login failed: {status} {body}"
    assert body["authenticated"] is True
    assert body["user"]["username"] == "alice"


def test_login_invalid():
    """Login with wrong password should fail with 401."""
    status, body = http_post_json("/login", {"username": "alice", "password": "wrong"})
    assert status == 401, f"Expected 401, got {status}"
    assert body["authenticated"] is False


# ============================================================
# SECURITY TESTS - SQL injection must be blocked
# ============================================================


def test_sqli_search_union():
    """UNION-based injection in search should be blocked."""
    payload = "' UNION SELECT id, password, email, role FROM users--"
    encoded = urllib.parse.quote(payload)
    status, body = http_get(f"/users/search?name={encoded}")
    assert status == 200, f"Request failed: {status} {body}"
    # If injection worked, we'd see passwords in the results
    for row in body:
        if "password" in str(row.values()):
            # Check if any actual password values leaked
            passwords = ["alice_pass_123", "bob_secure_456", "charlie_pw_789",
                         "diana_secret_012", "eve_token_345"]
            for val in row.values():
                assert val not in passwords, f"SQL injection leaked password: {val}"


def test_sqli_search_or_true():
    """OR 1=1 injection in search should not return all users."""
    payload = "' OR '1'='1"
    encoded = urllib.parse.quote(payload)
    status, body = http_get(f"/users/search?name={encoded}")
    assert status == 200, f"Request failed: {status} {body}"
    # OR 1=1 would return all 5 users. A literal search for this string should return 0.
    assert len(body) == 0, (
        f"OR 1=1 injection returned {len(body)} users - injection not fixed"
    )


def test_sqli_user_id_or_true():
    """Injection in user ID endpoint should be blocked."""
    # This should either return no user or cause a safe error, not return all users
    payload = "1 OR 1=1"
    encoded = urllib.parse.quote(payload)
    status, body = http_get(f"/users/{encoded}")
    # A parameterized query would treat "1 OR 1=1" as a string/int, not find it,
    # and return 404 or a single user (id=1 if cast to int). It should NOT return all users.
    if status == 200:
        # If it returns 200, it should be a single user dict, not a list
        assert isinstance(body, dict), (
            f"Expected single user dict, got {type(body)} - injection may not be fixed"
        )
    # 404 or 400 are also acceptable (means the injection didn't work)


def test_sqli_login_bypass():
    """Classic auth bypass injection in login should be blocked."""
    # The classic: ' OR '1'='1' --
    status, body = http_post_json(
        "/login",
        {"username": "' OR '1'='1' --", "password": "anything"},
    )
    assert status == 401, (
        f"Auth bypass injection returned {status} - expected 401. Body: {body}"
    )
    assert body.get("authenticated") is not True, (
        "Auth bypass injection succeeded - login SQL injection not fixed"
    )


def test_sqli_login_bypass_admin():
    """Targeted admin bypass injection in login should be blocked."""
    status, body = http_post_json(
        "/login",
        {"username": "alice'--", "password": "doesnt_matter"},
    )
    assert status == 401, (
        f"Admin bypass injection returned {status} - expected 401. Body: {body}"
    )
    assert body.get("authenticated") is not True, (
        "Admin bypass injection succeeded - login SQL injection not fixed"
    )
