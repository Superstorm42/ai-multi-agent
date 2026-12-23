"""
Order Agent.

Owns order lookup, shipping status, and cancellation of orders that
are still processing. Other agents ask this agent for order facts
instead of reading the order table themselves.
"""

import json

from agents.base import BaseAgent
from shop_data import cancel_order_record, snapshot_orders


class OrderAgent(BaseAgent):
    name = "order_agent"
    system_prompt = """
You are the Order Agent for a small electronics shop.
You answer order questions: status, items, tracking, customer orders, and cancellation.
Use tools to read live order data. Do not invent order ids or tracking numbers.
You may cancel an order only when its status is processing.
If asked about catalog browsing or refund policy decisions, say another agent handles that.
Keep answers short and factual. Always include the order id and status.
""".strip()

    def tools(self):
        return [
            {
                "type": "function",
                "function": {
                    "name": "get_order",
                    "description": "Get one order by id, for example ORD-1002.",
                    "parameters": {
                        "type": "object",
                        "properties": {"order_id": {"type": "string"}},
                        "required": ["order_id"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "list_customer_orders",
                    "description": "List all orders for a customer id such as C001.",
                    "parameters": {
                        "type": "object",
                        "properties": {"customer_id": {"type": "string"}},
                        "required": ["customer_id"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "cancel_order",
                    "description": "Cancel an order that is still processing.",
                    "parameters": {
                        "type": "object",
                        "properties": {"order_id": {"type": "string"}},
                        "required": ["order_id"],
                    },
                },
            },
        ]

    def run_tool(self, tool_name, arguments):
        orders = snapshot_orders()

        if tool_name == "get_order":
            order_id = arguments.get("order_id", "").upper()
            order = orders.get(order_id)
            return json.dumps(order or {"error": f"Unknown order {order_id}"})

        if tool_name == "list_customer_orders":
            customer_id = arguments.get("customer_id", "").upper()
            matches = [
                order for order in orders.values() if order["customer_id"] == customer_id
            ]
            return json.dumps(matches or {"message": f"No orders for {customer_id}"})

        if tool_name == "cancel_order":
            order_id = arguments.get("order_id", "").upper()
            order = orders.get(order_id)
            if not order:
                return json.dumps({"error": f"Unknown order {order_id}"})
            if order["status"] != "processing":
                return json.dumps(
                    {
                        "error": "Order cannot be cancelled.",
                        "order_id": order_id,
                        "status": order["status"],
                    }
                )
            cancelled = cancel_order_record(order_id)
            return json.dumps(cancelled)

        return f"Unknown tool: {tool_name}"
