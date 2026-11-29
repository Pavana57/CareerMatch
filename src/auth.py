import hashlib
import hmac
import os
import re
import secrets
import sqlite3
from pathlib import Path

DB_PATH = Path(os.getenv("CAREERMATCH_DB", "careermatch_users.db"))
ITERATIONS = 310_000

def _connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with _connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE COLLATE NOCASE,
                salt BLOB NOT NULL,
                password_hash BLOB NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)

def _hash_password(password: str, salt: bytes) -> bytes:
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, ITERATIONS)

def register_user(username: str, password: str):
    username = (username or "").strip()
    if not re.fullmatch(r"[A-Za-z0-9_.-]{3,30}", username):
        return False, "User ID must be 3–30 characters and use only letters, numbers, dot, underscore, or hyphen."
    if len(password or "") < 8:
        return False, "Password must contain at least 8 characters."
    salt = secrets.token_bytes(16)
    password_hash = _hash_password(password, salt)
    try:
        with _connect() as conn:
            conn.execute("INSERT INTO users(username, salt, password_hash) VALUES (?, ?, ?)",
                         (username, salt, password_hash))
        return True, "Account created. You can now log in."
    except sqlite3.IntegrityError:
        return False, "That User ID is already registered."

def authenticate_user(username: str, password: str):
    if not username or not password:
        return None
    with _connect() as conn:
        row = conn.execute("SELECT id, username, salt, password_hash FROM users WHERE username = ?",
                           (username.strip(),)).fetchone()
    if not row:
        return None
    candidate = _hash_password(password, row["salt"])
    if not hmac.compare_digest(candidate, row["password_hash"]):
        return None
    return {"id": row["id"], "username": row["username"]}
