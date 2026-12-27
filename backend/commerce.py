import json
from backend.database import get_connection


def search_restaurants(city, cuisine=None, open_only=True):
    """
    Search restaurants by city and optionally cuisine.
    """

    conn = get_connection()
    cursor = conn.cursor()

    query = """
        SELECT *
        FROM restaurants
        WHERE LOWER(city) = LOWER(?)
    """

    params = [city]

    if cuisine:
        query += " AND LOWER(cuisine) LIKE LOWER(?)"
        params.append(f"%{cuisine}%")

    if open_only:
        query += " AND is_open = 1"

    query += " ORDER BY rating DESC"

    cursor.execute(query, params)
    restaurants = cursor.fetchall()
    conn.close()

    return [dict(restaurant) for restaurant in restaurants]


def get_menu(restaurant_id, profile=None):
    """
    Retrieve restaurant menu and apply dietary and allergen filters.
    """

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT * FROM restaurants WHERE id = ?",
        (restaurant_id,)
    )

    restaurant = cursor.fetchone()

    if restaurant is None:
        conn.close()
        return {"error": "Restaurant not found"}

    cursor.execute(
        "SELECT * FROM dishes WHERE restaurant_id = ?",
        (restaurant_id,)
    )

    dishes = cursor.fetchall()
    conn.close()

    restaurant = dict(restaurant)
    menu = []

    for dish in dishes:
        dish = dict(dish)

        allergens = json.loads(dish["allergens"])

        if profile:
            diet = profile.get("diet", "nonveg")
            user_allergens = profile.get("allergens", [])

            # Dietary filtering
            if diet == "veg" and dish["veg_type"] != "veg":
                continue

            if diet == "jain":
                if dish["veg_type"] != "veg":
                    continue
                if not dish["jain_friendly"]:
                    continue

            if diet == "eggetarian":
                if dish["veg_type"] not in ["veg", "egg"]:
                    continue

            # Allergen filtering
            if set(allergens).intersection(user_allergens):
                continue

        dish["allergens"] = allergens
        menu.append(dish)

    return {
        "restaurant": restaurant,
        "menu": menu,
        "total_dishes": len(menu)
    }