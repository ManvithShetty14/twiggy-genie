# Architecture

```
Claude, Cursor, Inspector ──┐
                            ├──> /mcp ──┐
Genie web page ──> /chat ───┘           ├──> rules, catalog, cart, orders ──> Postgres
Genie web page ──> REST API ────────────┘
```

One FastAPI service on Render runs everything. The database is Postgres on Neon.

| File | Job |
|---|---|
| `rules.py` | Diet, allergen, closed-restaurant and travel time rules |
| `catalog.py`, `cart.py`, `orders.py` | The business logic |
| `routes/` | REST endpoints, a thin layer over the logic |
| `mcp_server.py` | MCP tools, a thin layer over the same logic |
| `agent.py` | Genie: an MCP client that runs the Gemini tool loop |
| `apps/web/index.html` | The chat page |

## Main decisions

**Rules live in code, not in the prompt.** REST and MCP both call the same functions, so no client can skip a check. The cart is checked again when the order is previewed and placed.

**The confirmation id is stored in the database.** `place_order` needs an id from `preview_order` that belongs to the user, is unused, is under 10 minutes old and still matches the cart. The row is locked while ordering, so one id can never create two orders. An AI that is tricked into skipping the preview has no valid id.

**A real "yes" is enforced twice.** Genie also blocks `place_order` unless the user has sent a message after the preview. Orders above ₹2,000 need a second reply.

**Prompt injection is removed at the source.** Some restaurant descriptions contain hidden instructions. No endpoint or tool returns descriptions, so the AI never reads them. The delivery address comes only from the user's profile.

**Ask or act.** Genie asks one question when the message has nothing to go on, or refers to something that doesn't exist. Otherwise it searches, fills the cart and shows a preview.

**Users are separated by token.** The user id comes from the signed token. No tool accepts a user id.

**Delivery time** is prep time plus travel: straight-line distance x 1.3 for roads, at 20 km/h. For a cart, the slowest dish counts.

**Order status is calculated** from the time since the order was placed, so there is no background job to fail.

## Known limits

- Chats are kept in memory, so a restart clears them, and the app must run as one instance. Carts and orders are safe in the database.
- MCP uses bearer tokens, not OAuth, so clients that only support OAuth can't connect.
- `/api/eval/token` is open to everyone because the graders need it. A real product would remove it.
- Search reads one city's dishes into memory. That is fine for 500 dishes, but a larger catalogue should filter in SQL.
