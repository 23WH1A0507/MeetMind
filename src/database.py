"""
Database module for user authentication and meeting storage.
Uses SQLite for persistence.
"""

import sqlite3
import json
from datetime import datetime
from pathlib import Path
import hashlib
import os

DB_PATH = Path.home() / ".meetmind" / "meetmind.db"
DB_PATH.parent.mkdir(exist_ok=True)


def get_db():
    """Get database connection."""
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Initialize database schema."""
    conn = get_db()
    cursor = conn.cursor()

    # Users table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Meetings table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS meetings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            transcript TEXT,
            summary TEXT,
            analysis JSON,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
    """)

    # Action Items table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS action_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            meeting_id INTEGER NOT NULL,
            task TEXT NOT NULL,
            owner TEXT,
            deadline TEXT,
            status TEXT DEFAULT 'open',
            FOREIGN KEY (meeting_id) REFERENCES meetings(id) ON DELETE CASCADE
        )
    """)

    conn.commit()
    conn.close()


def hash_password(password: str) -> str:
    """Hash password using SHA256."""
    return hashlib.sha256(password.encode()).hexdigest()


def signup_user(username: str, email: str, password: str) -> tuple[bool, str]:
    """
    Register a new user.
    Returns (success, message)
    """
    if len(username) < 3:
        return False, "Username must be at least 3 characters."
    if len(password) < 6:
        return False, "Password must be at least 6 characters."

    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO users (username, email, password_hash) VALUES (?, ?, ?)",
            (username, email, hash_password(password))
        )
        conn.commit()
        conn.close()
        return True, "✅ Account created! You can now log in."
    except sqlite3.IntegrityError as e:
        if "username" in str(e):
            return False, "❌ Username already taken."
        elif "email" in str(e):
            return False, "❌ Email already registered."
        return False, f"❌ {str(e)}"


def login_user(username: str, password: str) -> tuple[bool, str, int | None]:
    """
    Authenticate user.
    Returns (success, message, user_id)
    """
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, password_hash FROM users WHERE username = ?",
            (username,)
        )
        row = cursor.fetchone()
        conn.close()

        if not row:
            return False, "❌ Username not found.", None

        if row["password_hash"] != hash_password(password):
            return False, "❌ Incorrect password.", None

        return True, "✅ Logged in!", row["id"]
    except Exception as e:
        return False, f"❌ Login error: {str(e)}", None


def save_meeting(
    user_id: int,
    title: str,
    transcript: str,
    summary: str | list,
    analysis: dict
) -> int:
    """Save meeting to database. Returns meeting_id."""
    # Convert summary to string if it's a list
    if isinstance(summary, list):
        summary = "\n".join(summary)

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        """
        INSERT INTO meetings (user_id, title, transcript, summary, analysis)
        VALUES (?, ?, ?, ?, ?)
        """,
        (user_id, title, transcript, summary, json.dumps(analysis))
    )
    conn.commit()
    meeting_id = cursor.lastrowid
    conn.close()
    return meeting_id


def get_user_meetings(user_id: int, limit: int = 50) -> list[dict]:
    """Get all meetings for a user."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT id, title, created_at, summary
        FROM meetings
        WHERE user_id = ?
        ORDER BY created_at DESC
        LIMIT ?
        """,
        (user_id, limit)
    )
    meetings = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return meetings


def get_meeting(meeting_id: int, user_id: int) -> dict | None:
    """Get a specific meeting (verify ownership)."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT id, title, transcript, summary, analysis, created_at
        FROM meetings
        WHERE id = ? AND user_id = ?
        """,
        (meeting_id, user_id)
    )
    row = cursor.fetchone()
    conn.close()

    if row:
        data = dict(row)
        data["analysis"] = json.loads(data["analysis"]) if data["analysis"] else {}
        return data
    return None


def search_meetings(user_id: int, query: str) -> list[dict]:
    """Search meetings by title or summary."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT id, title, created_at, summary
        FROM meetings
        WHERE user_id = ? AND (title LIKE ? OR summary LIKE ?)
        ORDER BY created_at DESC
        """,
        (user_id, f"%{query}%", f"%{query}%")
    )
    meetings = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return meetings


def delete_meeting(meeting_id: int, user_id: int) -> bool:
    """Delete a meeting (verify ownership)."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "DELETE FROM meetings WHERE id = ? AND user_id = ?",
        (meeting_id, user_id)
    )
    conn.commit()
    deleted = cursor.rowcount > 0
    conn.close()
    return deleted
