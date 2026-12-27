import json
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

DB_PATH = BASE_DIR / "twiggy.db"


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def initialize_database():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS restaurants (
        id TEXT PRIMARY KEY,
        name TEXT,
        city TEXT,
        cuisine TEXT,
        description TEXT,
        lat REAL,
        lng REAL,
        rating REAL,
        open_hours TEXT,
        is_open INTEGER,
        price_band INTEGER
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS dishes (
        id TEXT PRIMARY KEY,
        restaurant_id TEXT,
        name TEXT,
        veg_type TEXT,
        jain_friendly INTEGER,
        spice_level INTEGER,
        allergens TEXT,
        price REAL,
        prep_minutes INTEGER,
        rating REAL,
        FOREIGN KEY (restaurant_id)
        REFERENCES restaurants(id)
    )
    """)

    with open(DATA_DIR / "restaurants.json", encoding="utf-8") as f:
        restaurants = json.load(f)

    with open(DATA_DIR / "dishes.json", encoding="utf-8") as f:
        dishes = json.load(f)

    cursor.executemany("""
    INSERT OR REPLACE INTO restaurants
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, [
        (
            r["id"], r["name"], r["city"], r["cuisine"],
            r["description"], r["lat"], r["lng"],
            r["rating"], r["open_hours"],
            int(r["is_open"]), r["price_band"]
        )
        for r in restaurants
    ])

    cursor.executemany("""
    INSERT OR REPLACE INTO dishes
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, [
        (
            d["id"], d["restaurant_id"], d["name"],
            d["veg_type"], int(d["jain_friendly"]),
            d["spice_level"], json.dumps(d["allergens"]),
            d["price"], d["prep_minutes"], d["rating"]
        )
        for d in dishes
    ])

    conn.commit()
    conn.close()

    print("Database initialized successfully!")
    print(f"Restaurants loaded: {len(restaurants)}")
    print(f"Dishes loaded: {len(dishes)}")


if __name__ == "__main__":
    initialize_database()