# Twiggy Genie

Order food from any AI assistant, over MCP. Built for India AI Open, Round 2.

- **Genie web app:** https://twiggy-api-jfgk.onrender.com
- **MCP server:** https://twiggy-api-jfgk.onrender.com/mcp (Streamable HTTP, bearer token)
- **API docs:** https://twiggy-api-jfgk.onrender.com/docs

It runs on Render's free plan, so the first request can take about a minute if the server was asleep.

## Get a test token

This creates a new user with the given profile and returns their token:

```bash
curl -X POST https://twiggy-api-jfgk.onrender.com/api/eval/token \
  -H "Content-Type: application/json" \
  -d '{"diet": "veg", "allergens": ["peanut"], "city": "Bengaluru", "budget": 500}'
```

- `diet`: `veg`, `jain`, `eggetarian` or `nonveg`
- `allergens`: any of `dairy`, `egg`, `gluten`, `peanut`, `shellfish`, `soy`, `tree_nut`
- `city`: `Bengaluru`, `Mumbai`, `Delhi`, `Hyderabad`, `Chennai` or `Pune`

## Connect an MCP client

MCP Inspector (needs Node 22 or newer):

```bash
npx @modelcontextprotocol/inspector --cli https://twiggy-api-jfgk.onrender.com/mcp \
  --transport http --header "Authorization: Bearer YOUR_TOKEN" --method tools/list
```

Cursor, in `.cursor/mcp.json`:

```json
{
  "mcpServers": {
    "twiggy": {
      "url": "https://twiggy-api-jfgk.onrender.com/mcp",
      "headers": { "Authorization": "Bearer YOUR_TOKEN" }
    }
  }
}
```

| Tool | What it does |
|---|---|
| `search_restaurants` | Finds open restaurants and dishes that are safe for the user |
| `get_menu` | Full menu, with the reason if a dish can't be ordered |
| `add_to_cart` | Adds a dish after checking diet, allergens and opening status |
| `update_cart_item` | Changes a quantity, or removes a dish |
| `view_cart` | Shows the cart |
| `preview_order` | Returns the total and a confirmation id that lasts 10 minutes |
| `place_order` | Places the order, only with a valid confirmation id |
| `track_order` | Shows the order status |
| `cancel_order` | Cancels before the food is out for delivery |
| `get_past_orders` | Shows the user's most ordered dishes, for "my usual" |

## Features

- Login, and a profile with address, diet, allergens and budget
- Search by cuisine, veg, price, rating, spice and delivery time
- Order simulator from PLACED to DELIVERED, 10x faster than real life
- Streaming chat with a visible tool trace, a live cart and order status updates
- Safety rules in code: see [ARCHITECTURE.md](ARCHITECTURE.md)
- Bonus: Hinglish, and voice in and out

## Eval results

`evals/run_evals.py` sends the sample intents to Genie as real users, says "yes" where needed, and checks every cart against the original dataset.

| Metric | Result |
|---|---|
| Intents run | 30 |
| Task success | 26/30 (87%) |
| Constraint violations | 0 |
| Average tool calls per intent | 2.8 |
| Average latency per message | 8.0 s |
| Slowest message | 20.0 s |
| Average cost per intent | $0.0041 |

Costs use Gemini 3.5 Flash-Lite's paid prices. The project itself runs on the free tier.

**One failure and its fix:** For "jain food, gluten free", Genie asked which cuisine the user wanted instead of choosing a dish. My prompt didn't say that a diet or allergy is enough to act on. I added that rule, with this request as an example, and ran the evals again. The final run passed 26 of 30 intents with 0 constraint violations. Three of the 4 failures asked for biryani in Delhi or Pune, where the dataset has none. Genie said so and offered another dish, but my script still expected an order. The fourth, "a dessert under 150", hit the step limit.

## Run it yourself

You need Python 3.12 or newer and a Postgres database.

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r apps/api/requirements.txt
```

Create `apps/api/.env`:

```
DATABASE_URL="postgresql://..."
GEMINI_API_KEY="..."
JWT_SECRET="any long random string"
```

Then, from the repo root:

```bash
python -m apps.api.app.create_tables
python -m apps.api.app.seed
fastapi dev apps/api/app/main.py       # http://localhost:8000

python -m pytest apps/api/tests        # tests
python apps/api/check_mcp.py           # MCP check
python evals/run_evals.py              # evals
```
