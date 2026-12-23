"""
Refund Agent.

Owns refund eligibility and refund records.

Communication example
---------------------
A refund decision needs order facts (status, delivery date, total).
The Refund Agent does not open the order table. It uses the tool
ask_order_agent(), which sends an AgentMessage through the hub:

    refund_agent -> order_agent : "Please send details for ORD-1001"
    order_agent  -> refund_agent: order facts
    refund_agent then decides and replies to the supervisor.
"""

import json
from datetime import date, datetime

from agents.base import BaseAgent
from messages import AgentMessage
from shop_data import create_refund_record, snapshot_refunds


RETURN_WINDOW_DAYS = 14


class RefundAgent(BaseAgent):
    name = "refund_agent"
    system_prompt = f"""
You are the Refund Agent for a small electronics shop.
You decide refund questions and can open a refund record.

Rules:
- Ask the Order Agent for order details before deciding. Do not guess order status.
- Delivered orders can be refunded within {RETURN_WINDOW_DAYS} days of delivery.
- Processing orders should be cancelled by the Order Agent; a refund is not the first step.
- Shipped orders cannot be refunded until they are delivered.
- Damaged items on a delivered order inside the window are eligible.
- Use create_refund only after you confirm eligibility.
- Keep answers short and include eligibility, reason, and any refund id.
""".strip()

    def tools(self):
        return [
            {
                "type": "function",
                "function": {
                    "name": "ask_order_agent",
                    "description": (
                        "Send a message to the Order Agent and wait for order facts. "
                        "Use this before any refund decision."
                    ),
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "order_id": {"type": "string"},
                            "question": {
                                "type": "string",
                                "description": "What you need to know about the order.",
                            },
                        },
                        "required": ["order_id", "question"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "get_refunds_for_order",
                    "description": "List existing refund records for an order id.",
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
                    "name": "create_refund",
                    "description": "Create a refund record after eligibility is confirmed.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "order_id": {"type": "string"},
                            "reason": {"type": "string"},
                            "amount": {"type": "number"},
                        },
                        "required": ["order_id", "reason", "amount"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "days_since",
                    "description": "Return how many days have passed since a YYYY-MM-DD date.",
                    "parameters": {
                        "type": "object",
                        "properties": {"iso_date": {"type": "string"}},
                        "required": ["iso_date"],
                    },
                },
            },
        ]

    def run_tool(self, tool_name, arguments):
        if tool_name == "ask_order_agent":
            return self._ask_order_agent(
                order_id=arguments.get("order_id", ""),
                question=arguments.get("question", ""),
            )

        if tool_name == "get_refunds_for_order":
            order_id = arguments.get("order_id", "").upper()
            matches = [
                refund
                for refund in snapshot_refunds().values()
                if refund["order_id"] == order_id
            ]
            return json.dumps(matches or {"message": f"No refunds for {order_id}"})

        if tool_name == "create_refund":
            order_id = arguments.get("order_id", "").upper()
            reason = arguments.get("reason", "No reason given")
            amount = float(arguments.get("amount", 0))
            record = create_refund_record(order_id, reason, amount)
            return json.dumps(record)

        if tool_name == "days_since":
            iso_date = arguments.get("iso_date", "")
            try:
                then = datetime.strptime(iso_date, "%Y-%m-%d").date()
            except ValueError:
                return json.dumps({"error": f"Invalid date {iso_date}"})
            return json.dumps({"days": (date.today() - then).days})

        return f"Unknown tool: {tool_name}"

    def _ask_order_agent(self, order_id, question):
        """
        Agent-to-agent communication.

        This method builds an AgentMessage and asks the hub to deliver it.
        The Order Agent receives the message, uses its own tools, and
        returns a response message. The Refund Agent only sees that reply.
        """
        if self.hub is None:
            return "Communication hub is not available."

        request = AgentMessage(
            sender=self.name,
            receiver="order_agent",
            content=(
                f"Refund Agent needs order facts.\n"
                f"Order id: {order_id}\n"
                f"Question: {question}\n"
                "Please reply with status, items, total, placed_on, delivered_on, "
                "and whether the order can still be cancelled."
            ),
            message_type="request",
        )
        reply = self.hub.send(request)
        return reply.content
