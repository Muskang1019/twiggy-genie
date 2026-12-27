import hashlib
from backend.database import get_connection


def get_user_key(token):
    """Create a unique cart identifier from the user's token."""
    return hashlib.sha256(token.encode()).hexdigest()


def create_cart_table():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS cart_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_key TEXT NOT NULL,
            dish_id TEXT NOT NULL,
            quantity INTEGER NOT NULL DEFAULT 1,
            UNIQUE(user_key, dish_id),
            FOREIGN KEY (dish_id) REFERENCES dishes(id)
        )
    """)

    conn.commit()
    conn.close()


def add_to_cart(token, dish_id, quantity=1):
    if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity <= 0:
        return {"error": "Quantity must be a positive integer"}

    user_key = get_user_key(token)

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT id, price FROM dishes WHERE id = ?",
        (dish_id,)
    )
    dish = cursor.fetchone()

    if dish is None:
        conn.close()
        return {"error": "Dish not found"}

    cursor.execute("""
        INSERT INTO cart_items (user_key, dish_id, quantity)
        VALUES (?, ?, ?)
        ON CONFLICT(user_key, dish_id)
        DO UPDATE SET quantity = quantity + excluded.quantity
    """, (user_key, dish_id, quantity))

    conn.commit()
    conn.close()

    return {"message": "Dish added to cart", "dish_id": dish_id}


def view_cart(token):
    user_key = get_user_key(token)

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            d.id AS dish_id,
            d.name AS dish_name,
            d.price,
            d.restaurant_id,
            r.name AS restaurant_name,
            r.is_open,
            ci.quantity,
            d.price * ci.quantity AS subtotal
        FROM cart_items ci
        JOIN dishes d ON ci.dish_id = d.id
        JOIN restaurants r ON d.restaurant_id = r.id
        WHERE ci.user_key = ?
        ORDER BY r.name, d.name
    """, (user_key,))

    items = [dict(row) for row in cursor.fetchall()]
    conn.close()

    total = sum(item["subtotal"] for item in items)

    return {
        "items": items,
        "total_items": sum(item["quantity"] for item in items),
        "total_price": round(total, 2)
    }


def update_cart_quantity(token, dish_id, quantity):
    if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity <= 0:
        return {"error": "Quantity must be a positive integer"}

    user_key = get_user_key(token)

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE cart_items
        SET quantity = ?
        WHERE user_key = ? AND dish_id = ?
    """, (quantity, user_key, dish_id))

    updated = cursor.rowcount
    conn.commit()
    conn.close()

    if updated == 0:
        return {"error": "Dish not found in cart"}

    return {"message": "Cart quantity updated"}


def remove_from_cart(token, dish_id):
    user_key = get_user_key(token)

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        DELETE FROM cart_items
        WHERE user_key = ? AND dish_id = ?
    """, (user_key, dish_id))

    removed = cursor.rowcount
    conn.commit()
    conn.close()

    if removed == 0:
        return {"error": "Dish not found in cart"}

    return {"message": "Dish removed from cart"}