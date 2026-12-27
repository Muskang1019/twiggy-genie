# Twiggy Genie – AI-Powered Food Ordering Agent

## Project Overview

Twiggy Genie is an AI-powered food ordering assistant built for the AccioJob AI Open Exam Round 2.

It allows users to discover restaurants, explore menus, manage shopping carts, preview orders, place orders, track deliveries, and cancel orders through a conversational AI interface.

The system combines a FastAPI commerce backend, an authenticated Model Context Protocol (MCP) server, and a Gemini-powered AI agent.

## Technology Stack

- Python
- FastAPI
- SQLite
- Google Gemini API
- Model Context Protocol (MCP)
- HTML, CSS, JavaScript
- Uvicorn

## Main Features

### 1. User Authentication
- Creates authenticated user profiles.
- Generates bearer tokens.
- Supports dietary preferences, allergies, city, and budget.
- Uses token-based authentication.

### 2. Restaurant Discovery
- Searches restaurants by city.
- Supports cuisine filtering.
- Identifies currently open restaurants.
- Provides restaurant details and ratings.

### 3. Menu Management
- Retrieves restaurant menus.
- Filters dishes according to dietary preferences.
- Excludes dishes containing declared allergens.
- Supports vegetarian, Jain, eggetarian, and non-vegetarian profiles.

### 4. Cart Management
- Add dishes to the cart.
- View cart contents.
- Update item quantities.
- Remove dishes.
- Calculate cart totals.

### 5. Order Management
- Preview orders before placement.
- Generate unique confirmation IDs.
- Require additional confirmation for orders exceeding ₹2,000.
- Place confirmed orders.
- Track order status.
- Cancel orders.

### 6. AI Agent
- Uses Google Gemini for natural-language conversations.
- Connects to MCP tools.
- Maintains conversation history.
- Supports conversational restaurant discovery and ordering.
- Uses system instructions to resist prompt injection from untrusted restaurant descriptions.

## Project Architecture

```text
twiggy-genie/
│
├── backend/
│   ├── main.py
│   ├── auth.py
│   ├── database.py
│   ├── commerce.py
│   ├── cart.py
│   ├── order.py
│   └── agent.py
│
├── mcp_server/
│   ├── __init__.py
│   ├── server.py
│   └── tools.py
│
├── frontend/
│   └── index.html
│
├── data/
│
├── evaluations/
│
├── requirements.txt
├── README.md
├── ARCHITECTURE.md
└── .env
```

## MCP Tools

The MCP server exposes the following tools:

1. search_restaurants
2. get_menu
3. add_to_cart
4. view_cart
5. preview_order
6. place_order
7. track_order
8. cancel_order

The MCP server uses Streamable HTTP transport and bearer-token authentication.

## Installation

### 1. Clone or download the project

Open the project directory in VS Code.

### 2. Create a virtual environment

```bash
python -m venv venv
```

### 3. Activate the virtual environment

Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

### 5. Configure environment variables

Create a `.env` file in the project root:

```env
GOOGLE_API_KEY=your_google_gemini_api_key
MCP_SERVER_URL=http://127.0.0.1:8001/mcp
```

Replace the placeholder with your actual Gemini API key.

### 6. Initialize the database

```bash
python backend/database.py
```

## Running the Application

Run the backend in Terminal 1:

```bash
python -m uvicorn backend.main:app --reload
```

Run the MCP server in Terminal 2:

```bash
python -m uvicorn mcp_server.server:app --host 127.0.0.1 --port 8001
```

Open the frontend:

```text
http://127.0.0.1:8000/ui/
```

API documentation:

```text
http://127.0.0.1:8000/docs
```

## API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| POST | /api/eval/token | Create user token |
| GET | /api/restaurants | Search restaurants |
| GET | /api/restaurants/{id}/menu | Retrieve menu |
| POST | /api/cart/add | Add item |
| GET | /api/cart | View cart |
| PUT | /api/cart/update | Update quantity |
| DELETE | /api/cart/remove/{dish_id} | Remove item |
| POST | /api/orders/preview | Preview order |
| POST | /api/orders/place | Place order |
| GET | /api/orders/{order_id} | Track order |
| POST | /api/orders/{order_id}/cancel | Cancel order |
| POST | /api/chat | Chat with Genie |

Authenticated endpoints require a bearer token.

## Security and Guardrails

- Bearer-token authentication.
- Dietary preference enforcement.
- Allergen filtering.
- Budget validation.
- Restaurant availability validation.
- Explicit order confirmation.
- Additional confirmation for orders above ₹2,000.
- Protection against prompt injection through untrusted restaurant descriptions.

## Dataset

The project uses a local restaurant and dish dataset containing:

- 120 restaurants.
- 3,000 dishes.
- Multiple Indian cities.
- Dietary classifications.
- Allergen information.
- Dish prices and ratings.
- Restaurant availability information.

## Evaluation

The project includes sample user intents for evaluating restaurant discovery, menu filtering, cart operations, order management, and AI-agent behavior.

Evaluation results should be recorded in the `evaluations/` directory.

## Future Improvements

- Improve recommendation accuracy.
- Add real-time delivery tracking.
- Improve delivery-time estimation using user location.
- Add more comprehensive automated evaluations.
- Improve frontend responsiveness.

## Author

Developed as part of the AccioJob AI Open Exam Round 2.