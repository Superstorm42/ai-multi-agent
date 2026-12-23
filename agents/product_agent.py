"""
Product Agent.

Owns catalog questions: search, price, stock, restock dates.
It does not look up orders or refunds. If a customer mixes topics,
the supervisor talks to this agent only for the product part.
"""

import json

from agents.base import BaseAgent
from shop_data import snapshot_products


class ProductAgent(BaseAgent):
    name = "product_agent"
    system_prompt = """
You are the Product Agent for a small electronics shop.
You answer only product questions: catalog search, price, stock, and restock dates.
Use tools to read live catalog data. Do not invent products, prices, or stock.
If asked about orders or refunds, say that another agent handles those topics.
Keep answers short and factual.
""".strip()

    def tools(self):
        return [
            {
                "type": "function",
                "function": {
                    "name": "search_products",
                    "description": "Search the catalog by name, category, or keyword.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "query": {
                                "type": "string",
                                "description": "Search text, for example 'keyboard' or 'audio'.",
                            }
                        },
                        "required": ["query"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "get_product",
                    "description": "Get full details for one product id such as P101.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "product_id": {"type": "string"},
                        },
                        "required": ["product_id"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "list_in_stock_products",
                    "description": "List every product that currently has stock greater than zero.",
                    "parameters": {"type": "object", "properties": {}},
                },
            },
        ]

    def run_tool(self, tool_name, arguments):
        products = snapshot_products()

        if tool_name == "search_products":
            query = arguments.get("query", "").lower()
            matches = [
                product
                for product in products.values()
                if query in product["name"].lower()
                or query in product["category"].lower()
                or query in product["description"].lower()
            ]
            return json.dumps(matches or {"message": "No matching products."})

        if tool_name == "get_product":
            product_id = arguments.get("product_id", "").upper()
            product = products.get(product_id)
            return json.dumps(product or {"error": f"Unknown product {product_id}"})

        if tool_name == "list_in_stock_products":
            in_stock = [product for product in products.values() if product["stock"] > 0]
            return json.dumps(in_stock)

        return f"Unknown tool: {tool_name}"
