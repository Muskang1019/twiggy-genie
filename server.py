import contextlib
from contextvars import ContextVar

from mcp.server import MCPServer
from starlette.applications import Starlette
from starlette.routing import Mount
from starlette.responses import JSONResponse
from starlette.middleware import Middleware

from backend.auth import get_user_profile

from mcp_server.tools import (
    search_restaurants_tool,
    get_menu_tool,
    add_to_cart_tool,
    view_cart_tool,
    preview_order_tool,
    place_order_tool,
    track_order_tool,
    cancel_order_tool
)


current_token = ContextVar("current_token", default=None)

mcp = MCPServer("Twiggy Genie")


class BearerAuthMiddleware:

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):

        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        headers = dict(scope.get("headers", []))
        authorization = headers.get(b"authorization", b"").decode()

        if not authorization.startswith("Bearer "):
            response = JSONResponse(
                {"error": "Bearer token required"},
                status_code=401
            )
            await response(scope, receive, send)
            return

        token = authorization.split(" ", 1)[1].strip()

        if not get_user_profile(token):
            response = JSONResponse(
                {"error": "Invalid or expired token"},
                status_code=401
            )
            await response(scope, receive, send)
            return

        context_token = current_token.set(token)

        try:
            await self.app(scope, receive, send)
        finally:
            current_token.reset(context_token)


@mcp.tool()
def search_restaurants(cuisine: str = ""):
    """Search restaurants in the authenticated user's city."""
    return search_restaurants_tool(current_token.get(), cuisine or None)


@mcp.tool()
def get_menu(restaurant_id: str):
    """Get a restaurant menu filtered by user preferences."""
    return get_menu_tool(current_token.get(), restaurant_id)


@mcp.tool()
def add_to_cart(dish_id: str, quantity: int = 1):
    """Add a dish to the user's cart."""
    return add_to_cart_tool(current_token.get(), dish_id, quantity)


@mcp.tool()
def view_cart():
    """View the user's cart."""
    return view_cart_tool(current_token.get())


@mcp.tool()
def preview_order():
    """Preview the cart and generate a confirmation ID."""
    return preview_order_tool(current_token.get())


@mcp.tool()
def place_order(confirmation_id: str, confirm_large_order: bool = False):
    """Place an order using a valid confirmation ID."""
    return place_order_tool(
        current_token.get(),
        confirmation_id,
        confirm_large_order
    )


@mcp.tool()
def track_order(order_id: str):
    """Track an existing order."""
    return track_order_tool(current_token.get(), order_id)


@mcp.tool()
def cancel_order(order_id: str):
    """Cancel an existing order."""
    return cancel_order_tool(current_token.get(), order_id)


@contextlib.asynccontextmanager
async def lifespan(app):
    async with mcp.session_manager.run():
        yield


mcp_app = mcp.streamable_http_app()

app = Starlette(
    routes=[
        Mount("/", app=mcp_app)
    ],
    middleware=[
        Middleware(BearerAuthMiddleware)
    ],
    lifespan=lifespan
)

