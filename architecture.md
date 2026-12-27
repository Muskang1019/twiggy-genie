# Twiggy Genie – System Architecture

## 1. Overview

Twiggy Genie is an AI-powered food ordering system consisting of three main components:

1. FastAPI Commerce Backend
2. Authenticated MCP Server
3. Gemini-Powered AI Agent

A web frontend provides the interface through which users interact with the AI agent.

## 2. High-Level Architecture

```text
                 USER
                   |
                   v
          FRONTEND (HTML/CSS/JS)
                   |
                   v
          FASTAPI BACKEND
             Port 8000
                   |
          +--------+--------+
          |                 |
          v                 v
     AUTHENTICATION     AI AGENT
          |                 |
          |                 v
          |           GEMINI API
          |                 |
          |                 v
          |            MCP CLIENT
          |                 |
          |                 v
          |          MCP SERVER
          |             Port 8001
          |                 |
          |          +------+------+
          |          |             |
          v          v             v
                 MCP TOOLS
          |
          v
       SQLITE DATABASE
```

## 3. Component Description

### A. Frontend

Location: `frontend/index.html`

Responsibilities:

- Collect user dietary preferences.
- Collect allergen information.
- Collect city and budget.
- Request an authentication token.
- Provide a chat interface.
- Send user messages to the backend.
- Display Genie responses.

### B. FastAPI Backend

Location: `backend/`

Main files:

| File | Responsibility |
|---|---|
| main.py | API routes and application startup |
| auth.py | Token generation and profile authentication |
| database.py | Database connection and initialization |
| commerce.py | Restaurant and menu operations |
| cart.py | Cart operations |
| order.py | Order preview, placement, tracking, and cancellation |
| agent.py | Gemini agent and MCP client integration |

The backend handles authentication, commerce operations, and communication with the AI agent.

### C. SQLite Database

The SQLite database stores:

- Restaurant information.
- Dish information.
- User authentication records.
- Shopping carts.
- Orders.
- Order items.
- Order confirmation records.

The restaurant and dish datasets contain 120 restaurants and 3,000 dishes.

### D. MCP Server

Location: `mcp_server/`

The MCP server exposes commerce functionality as tools that the AI agent can call.

It uses Streamable HTTP transport at:

`http://127.0.0.1:8001/mcp`

Files:

- `server.py` – MCP server setup, tool registration, and authentication middleware.
- `tools.py` – Tool implementations and backend integration.

### E. AI Agent

Location: `backend/agent.py`

The AI agent uses Google's Gemini API.

Responsibilities:

- Understand natural-language requests.
- Select appropriate MCP tools.
- Execute tool calls.
- Interpret tool results.
- Maintain conversation history.
- Respond to users in natural language.

## 4. Authentication Flow

1. The user submits a profile through the frontend.
2. The frontend sends the profile to `POST /api/eval/token`.
3. The backend validates the profile.
4. A bearer token is generated.
5. The token is stored securely as a hash.
6. The frontend uses the token for authenticated requests.
7. The MCP server validates the bearer token before processing tool requests.

## 5. Restaurant Search and Menu Flow

1. The user asks Genie to find restaurants.
2. Gemini identifies the required operation.
3. The agent calls the `search_restaurants` MCP tool.
4. The MCP server retrieves restaurant information.
5. The backend filters restaurants according to the requested city and availability.
6. The result is returned to the agent.
7. Genie presents the results to the user.

Menu retrieval follows a similar process using `get_menu`, with dietary and allergen filtering.

## 6. Cart Flow

The cart supports the following operations:

- `add_to_cart`
- `view_cart`
- Cart quantity updates.
- Cart item removal.

Cart records are associated with the authenticated user's token.

## 7. Order Flow

```text
User Request
     |
     v
Add Items to Cart
     |
     v
View Cart
     |
     v
Preview Order
     |
     v
Generate Confirmation ID
     |
     v
User Confirms Order
     |
     v
Place Order
     |
     v
Track or Cancel Order
```

Order preview checks:

- Cart contents.
- Restaurant availability