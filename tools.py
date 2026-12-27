from backend.auth import get_user_profile
from backend.commerce import search_restaurants, get_menu
from backend.cart import add_to_cart, view_cart
from backend.order import (
    preview_order,
    place_order,
    track_order,
    cancel_order
)


def validate_token(token):
    profile = get_user_profile(token)

    if profile is None:
        raise ValueError("Invalid or expired authentication token")

    return profile


def search_restaurants_tool(token: str, cuisine: str = None):
    profile = validate_token(token)

    restaurants = search_restaurants(
        city=profile["city"],
        cuisine=cuisine
    )

    return {
        "restaurants": restaurants,
        "total": len(restaurants)
    }


def get_menu_tool(token: str, restaurant_id: str):
    profile = validate_token(token)

    return get_menu(restaurant_id, profile)


def add_to_cart_tool(token: str, dish_id: str, quantity: int = 1):
    validate_token(token)

    return add_to_cart(token, dish_id, quantity)


def view_cart_tool(token: str):
    validate_token(token)

    return view_cart(token)


def preview_order_tool(token: str):
    profile = validate_token(token)

    return preview_order(token, profile)


def place_order_tool(
    token: str,
    confirmation_id: str,
    confirm_large_order: bool = False
):
    validate_token(token)

    return place_order(
        token,
        confirmation_id,
        confirm_large_order
    )


def track_order_tool(token: str, order_id: str):
    validate_token(token)

    return track_order(token, order_id)


def cancel_order_tool(token: str, order_id: str):
    validate_token(token)

    return cancel_order(token, order_id)