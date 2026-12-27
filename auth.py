import secrets
import hashlib
import json
import sqlite3

from datetime import datetime, timedelta, timezone
from backend.database import get_connection


ALLOWED_DIETS = ["veg", "jain", "eggetarian", "nonveg"]


def create_auth_table():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            token_hash TEXT UNIQUE,
            profile TEXT,
            expires_at TEXT
        )
    """)

    conn.commit()
    conn.close()


def create_user_token(profile):

    diet = profile.get("diet")
    allergens = profile.get("allergens", [])
    city = profile.get("city")
    budget = profile.get("budget", 500)

    if diet not in ALLOWED_DIETS:
        raise ValueError("Invalid dietary preference")

    if not isinstance(allergens, list):
        raise ValueError("Allergens must be a list")

    if not city or not isinstance(city, str):
        raise ValueError("City is required")

    if isinstance(budget, bool) or not isinstance(budget, (int, float)) or budget <= 0:
        raise ValueError("Invalid budget")

    clean_profile = {
        "diet": diet,
        "allergens": allergens,
        "city": city,
        "budget": budget
    }

    token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(token.encode()).hexdigest()

    expires_at = (
        datetime.now(timezone.utc) + timedelta(hours=24)
    ).isoformat()

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO users (token_hash, profile, expires_at)
        VALUES (?, ?, ?)
    """, (token_hash, json.dumps(clean_profile), expires_at))

    conn.commit()
    conn.close()

    return token


def get_user_profile(token):

    token_hash = hashlib.sha256(token.encode()).hexdigest()

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT profile, expires_at
        FROM users
        WHERE token_hash = ?
    """, (token_hash,))

    result = cursor.fetchone()
    conn.close()

    if result is None:
        return None

    expires_at = datetime.fromisoformat(result["expires_at"])

    if datetime.now(timezone.utc) >= expires_at:
        return None

    return json.loads(result["profile"])