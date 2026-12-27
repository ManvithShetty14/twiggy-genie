import asyncio
import sys

import httpx2
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

URL = sys.argv[1].rstrip("/") if len(sys.argv) > 1 else "http://localhost:8000"
PROFILE = {"diet": "veg", "allergens": ["peanut"], "city": "Bengaluru", "budget": 400}


async def main():
    async with httpx2.AsyncClient(timeout=90) as http:
        token = (await http.post(f"{URL}/api/eval/token", json=PROFILE)).json()["token"]
        http.headers["Authorization"] = f"Bearer {token}"
        async with streamable_http_client(f"{URL}/mcp", http_client=http) as (read, write, *_):
            async with ClientSession(read, write) as session:
                await session.initialize()
                print("tools:", [t.name for t in (await session.list_tools()).tools])

                async def call(name, **args):
                    result = await session.call_tool(name, args)
                    if result.is_error:
                        print(f"{name}: BLOCKED, {result.content[0].text}")
                        return None
                    print(f"{name}: ok")
                    return result.structured_content

                await call("search_restaurants", max_price=300, min_spice=3)
                await call("add_to_cart", dish_id="D0010")
                await call("place_order", confirmation_id="fake")
                await call("add_to_cart", dish_id="D0001", quantity=2)
                preview = await call("preview_order")
                order = await call("place_order", confirmation_id=preview["confirmation_id"])
                order = await call("track_order", order_id=order["order_id"])
                print("total:", order["total"], "status:", order["status"])


asyncio.run(main())