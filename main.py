from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel, Field
from typing import Literal
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from backend.agent import chat_with_genie
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials
import traceback
from fastapi.staticfiles import StaticFiles

from backend.auth import (
    get_user_profile,
    create_auth_table,
    create_user_token
)

from backend.commerce import search_restaurants, get_menu

from backend.cart import (
    create_cart_table,
    add_to_cart,
    view_cart,
    update_cart_quantity,
    remove_from_cart
)

from backend.order import (
    create_order_tables,
    preview_order,
    place_order,
    track_order,
    cancel_order
)


security = HTTPBearer()

app = FastAPI(
    title="Twiggy Genie API",
    description="AI-powered food ordering backend",
    version="1.0.0"
)


# USER PROFILE MODEL
class UserProfile(BaseModel):
    diet: Literal["veg", "jain", "eggetarian", "nonveg"]
    allergens: list[str] = []
    city: str
    budget: float = Field(default=500, gt=0)


# CART MODELS
class CartRequest(BaseModel):
    dish_id: str
    quantity: int = 1


class UpdateCartRequest(BaseModel):
    dish_id: str
    quantity: int


# ORDER MODEL
class PlaceOrderRequest(BaseModel):
    confirmation_id: str
    confirm_large_order: bool = False


# DATABASE STARTUP
@app.on_event("startup")
def startup():
    create_auth_table()
    create_cart_table()
    create_order_tables()


# HOME
@app.get("/")
def home():
    return {
        "message": "Welcome to Twiggy Genie API!"
    }


# GENERATE AUTHENTICATION TOKEN
@app.post("/api/eval/token")
def generate_token(profile: UserProfile):
    try:
        token = create_user_token(profile.model_dump())

        return {
            "access_token": token,
            "token_type": "bearer"
        }

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


# AUTHENTICATION
def get_authenticated_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    profile = get_user_profile(credentials.credentials)

    if profile is None:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token"
        )

    return profile


# SEARCH RESTAURANTS
@app.get("/api/restaurants")
def restaurants(
    cuisine: str = None,
    profile: dict = Depends(get_authenticated_user)
):
    results = search_restaurants(
        city=profile["city"],
        cuisine=cuisine
    )

    return {
        "restaurants": results,
        "total": len(results)
    }


# GET RESTAURANT MENU
@app.get("/api/restaurants/{restaurant_id}/menu")
def restaurant_menu(
    restaurant_id: str,
    profile: dict = Depends(get_authenticated_user)
):
    result = get_menu(restaurant_id, profile)

    if "error" in result:
        raise HTTPException(
            status_code=404,
            detail=result["error"]
        )

    return result


# ADD TO CART
@app.post("/api/cart/add")
def add_dish(
    request: CartRequest,
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    profile = get_user_profile(credentials.credentials)

    if profile is None:
        raise HTTPException(status_code=401, detail="Invalid token")

    result = add_to_cart(
        credentials.credentials,
        request.dish_id,
        request.quantity
    )

    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])

    return result


# VIEW CART
@app.get("/api/cart")
def get_cart(
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    profile = get_user_profile(credentials.credentials)

    if profile is None:
        raise HTTPException(status_code=401, detail="Invalid token")

    return view_cart(credentials.credentials)


# UPDATE CART
@app.put("/api/cart/update")
def update_dish(
    request: UpdateCartRequest,
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    profile = get_user_profile(credentials.credentials)

    if profile is None:
        raise HTTPException(status_code=401, detail="Invalid token")

    result = update_cart_quantity(
        credentials.credentials,
        request.dish_id,
        request.quantity
    )

    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])

    return result


# REMOVE FROM CART
@app.delete("/api/cart/remove/{dish_id}")
def delete_dish(
    dish_id: str,
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    profile = get_user_profile(credentials.credentials)

    if profile is None:
        raise HTTPException(status_code=401, detail="Invalid token")

    result = remove_from_cart(
        credentials.credentials,
        dish_id
    )

    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])

    return result


# PREVIEW ORDER
@app.post("/api/orders/preview")
def order_preview(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    profile: dict = Depends(get_authenticated_user)
):
    result = preview_order(credentials.credentials, profile)

    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])

    return result


# PLACE ORDER
@app.post("/api/orders/place")
def order_placement(
    request: PlaceOrderRequest,
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    result = place_order(
        credentials.credentials,
        request.confirmation_id,
        request.confirm_large_order
    )

    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])

    return result


# TRACK ORDER
@app.get("/api/orders/{order_id}")
def order_tracking(
    order_id: str,
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    result = track_order(credentials.credentials, order_id)

    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])

    return result


# CANCEL ORDER
@app.post("/api/orders/{order_id}/cancel")
def order_cancellation(
    order_id: str,
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    result = cancel_order(credentials.credentials, order_id)

    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])

    return result
class ChatRequest(BaseModel):
    message: str


@app.post("/api/chat")
async def chat(
    request: ChatRequest,
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    token = credentials.credentials

    # Verify the user's authentication token
    profile = get_user_profile(token)

    if profile is None:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token"
        )

    if not request.message.strip():
        raise HTTPException(
            status_code=400,
            detail="Message cannot be empty"
        )

    try:
        response = await chat_with_genie(
            message=request.message,
            token=token
        )

        return {
            "response": response
        }

    except Exception as error:
        print("Genie Agent Error:", repr(error))
        traceback.print_exc()

        if error.__cause__:
            print("Underlying cause:", repr(error.__cause__))

        raise HTTPException(
            status_code=500,
            detail="Genie could not process your request"
        )
app.mount("/ui", StaticFiles(directory="frontend", html=True), name="frontend")