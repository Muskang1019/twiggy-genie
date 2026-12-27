import json
import uuid
import math

from datetime import datetime, timedelta, timezone
from backend.database import get_connection
from backend.cart import get_user_key


def create_order_tables():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id TEXT PRIMARY KEY,
            user_key TEXT NOT NULL,
            restaurant_id TEXT NOT NULL,
            total_price REAL NOT NULL,
            status TEXT NOT NULL,
            eta_minutes INTEGER,
            created_at TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS order_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id TEXT NOT NULL,
            dish_id TEXT NOT NULL,
            dish_name TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            price REAL NOT NULL,
            FOREIGN KEY (order_id) REFERENCES orders(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS order_confirmations (
            confirmation_id TEXT PRIMARY KEY,
            user_key TEXT NOT NULL,
            cart_snapshot TEXT NOT NULL,
            total_price REAL NOT NULL,
            expires_at TEXT NOT NULL,
            used INTEGER DEFAULT 0
        )
    """)

    conn.commit()
    conn.close()


def calculate_eta(restaurant, items):
    city_centres = {
        "bengaluru": (12.9716, 77.5946),
        "mumbai": (19.0760, 72.8777),
        "delhi": (28.6139, 77.2090),
        "hyderabad": (17.3850, 78.4867),
        "chennai": (13.0827, 80.2707),
        "pune": (18.5204, 73.8567)
    }

    centre = city_centres.get(restaurant["city"].lower())

    if centre is None:
        travel_minutes = 30
    else:
        lat1, lng1 = centre
        lat2, lng2 = restaurant["lat"], restaurant["lng"]

        radius = 6371

        dlat = math.radians(lat2 - lat1)
        dlng = math.radians(lng2 - lng1)

        a = (
            math.sin(dlat / 2) ** 2
            + math.cos(math.radians(lat1))
            * math.cos(math.radians(lat2))
            * math.sin(dlng / 2) ** 2
        )

        distance = 2 * radius * math.atan2(
            math.sqrt(a), math.sqrt(1 - a)
        )

        travel_minutes = round((distance / 25) * 60)

    preparation_minutes = max(
        item["prep_minutes"] for item in items
    )

    return preparation_minutes + travel_minutes


def preview_order(token, profile):
    user_key = get_user_key(token)

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT d.id AS dish_id,
               d.name AS dish_name,
               d.price,
               d.restaurant_id,
               d.veg_type,
               d.jain_friendly,
               d.allergens,
               d.prep_minutes,
               r.name AS restaurant_name,
               r.city,
               r.lat,
               r.lng,
               r.is_open,
               ci.quantity
        FROM cart_items ci
        JOIN dishes d ON ci.dish_id = d.id
        JOIN restaurants r ON d.restaurant_id = r.id
        WHERE ci.user_key = ?
    """, (user_key,))

    rows = cursor.fetchall()

    if not rows:
        conn.close()
        return {"error": "Your cart is empty"}

    items = [dict(row) for row in rows]

    restaurant_ids = set(
        item["restaurant_id"] for item in items
    )

    if len(restaurant_ids) > 1:
        conn.close()
        return {
            "error": "Please order from one restaurant at a time"
        }

    restaurant = items[0]

    if restaurant["is_open"] != 1:
        conn.close()
        return {"error": "Restaurant is currently closed"}

    if restaurant["city"].lower() != profile["city"].lower():
        conn.close()
        return {
            "error": "Restaurant is outside your selected city"
        }

    for item in items:
        allergens = json.loads(item["allergens"])

        if profile["diet"] == "veg" and item["veg_type"] != "veg":
            conn.close()
            return {
                "error": "Cart contains a non-vegetarian dish"
            }

        if profile["diet"] == "jain":
            if (
                item["veg_type"] != "veg"
                or not item["jain_friendly"]
            ):
                conn.close()
                return {
                    "error": "Cart contains a dish unsuitable for Jain preference"
                }

        if profile["diet"] == "eggetarian":
            if item["veg_type"] not in ["veg", "egg"]:
                conn.close()
                return {
                    "error": "Cart contains a non-vegetarian dish"
                }

        if {a.lower() for a in allergens}.intersection(
            a.lower() for a in profile.get("allergens", [])
        ):
            conn.close()
            return {
                "error": "Cart contains an allergen-restricted dish"
            }

    total = sum(
        item["price"] * item["quantity"]
        for item in items
    )

    # Budget restriction
    budget = float(profile["budget"])

    if total > budget:
        conn.close()
        return {
            "error": (
                f"Your order total is ₹{total:.2f}, "
                f"which exceeds your budget of ₹{budget:.2f}."
            )
        }

    eta = calculate_eta(restaurant, items)

    confirmation_id = str(uuid.uuid4())

    expires_at = (
        datetime.now(timezone.utc) + timedelta(minutes=10)
    ).isoformat()

    cursor.execute("""
        INSERT INTO order_confirmations
        (confirmation_id, user_key, cart_snapshot, total_price, expires_at)
        VALUES (?, ?, ?, ?, ?)
    """, (
        confirmation_id,
        user_key,
        json.dumps(items),
        total,
        expires_at
    ))

    conn.commit()
    conn.close()

    return {
        "message": "Order preview created",
        "confirmation_id": confirmation_id,
        "restaurant": restaurant["restaurant_name"],
        "items": [
            {
                "dish_id": item["dish_id"],
                "dish_name": item["dish_name"],
                "quantity": item["quantity"],
                "price": item["price"]
            }
            for item in items
        ],
        "total_price": round(total, 2),
        "eta_minutes": eta,
        "requires_extra_confirmation": total > 2000,
        "confirmation_expires_in_minutes": 10
    }


def place_order(token, confirmation_id, confirm_large_order=False):
    user_key = get_user_key(token)

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT * FROM order_confirmations
        WHERE confirmation_id = ? AND user_key = ?
    """, (confirmation_id, user_key))

    confirmation = cursor.fetchone()

    if confirmation is None:
        conn.close()
        return {"error": "Invalid confirmation ID"}

    if confirmation["used"]:
        conn.close()
        return {
            "error": "This confirmation has already been used"
        }

    expires_at = datetime.fromisoformat(
        confirmation["expires_at"]
    )

    if datetime.now(timezone.utc) >= expires_at:
        conn.close()
        return {
            "error": "Confirmation has expired. Preview your order again"
        }

    if (
        confirmation["total_price"] > 2000
        and not confirm_large_order
    ):
        conn.close()
        return {
            "error": (
                "This order exceeds ₹2000. "
                "Explicit extra confirmation is required."
            )
        }

    items = json.loads(confirmation["cart_snapshot"])

    restaurant_id = items[0]["restaurant_id"]

    cursor.execute(
        "SELECT is_open FROM restaurants WHERE id = ?",
        (restaurant_id,)
    )

    restaurant = cursor.fetchone()

    if restaurant is None or restaurant["is_open"] != 1:
        conn.close()
        return {"error": "Restaurant is currently closed"}

    order_id = "ORD-" + uuid.uuid4().hex[:10].upper()

    eta = calculate_eta(items[0], items)

    cursor.execute("""
        INSERT INTO orders
        (id, user_key, restaurant_id, total_price, status, eta_minutes, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        order_id,
        user_key,
        restaurant_id,
        confirmation["total_price"],
        "confirmed",
        eta,
        datetime.now(timezone.utc).isoformat()
    ))

    for item in items:
        cursor.execute("""
            INSERT INTO order_items
            (order_id, dish_id, dish_name, quantity, price)
            VALUES (?, ?, ?, ?, ?)
        """, (
            order_id,
            item["dish_id"],
            item["dish_name"],
            item["quantity"],
            item["price"]
        ))

    cursor.execute("""
        UPDATE order_confirmations
        SET used = 1
        WHERE confirmation_id = ?
    """, (confirmation_id,))

    cursor.execute(
        "DELETE FROM cart_items WHERE user_key = ?",
        (user_key,)
    )

    conn.commit()
    conn.close()

    return {
        "message": "Order placed successfully",
        "order_id": order_id,
        "status": "confirmed",
        "total_price": confirmation["total_price"],
        "eta_minutes": eta
    }


def track_order(token, order_id):
    user_key = get_user_key(token)

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT * FROM orders
        WHERE id = ? AND user_key = ?
    """, (order_id, user_key))

    order = cursor.fetchone()
    conn.close()

    if order is None:
        return {"error": "Order not found"}

    return dict(order)


def cancel_order(token, order_id):
    user_key = get_user_key(token)

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT status FROM orders
        WHERE id = ? AND user_key = ?
    """, (order_id, user_key))

    order = cursor.fetchone()

    if order is None:
        conn.close()
        return {"error": "Order not found"}

    if order["status"] in ["cancelled", "delivered"]:
        conn.close()
        return {"error": "This order cannot be cancelled"}

    cursor.execute("""
        UPDATE orders
        SET status = 'cancelled'
        WHERE id = ? AND user_key = ?
    """, (order_id, user_key))

    conn.commit()
    conn.close()

    return {
        "message": "Order cancelled successfully",
        "order_id": order_id,
        "status": "cancelled"
    }