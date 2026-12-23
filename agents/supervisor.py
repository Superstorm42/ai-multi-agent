"""
Supervisor Agent.

The customer never talks to specialists directly. Every hardcoded user
message arrives here first.

Supervisor communication pattern
-------------------------------
1. Read the customer message.
2. Decide which specialist (or specialists) should help.
3. Call a delegate tool. Each delegate tool sends an AgentMessage
   through the hub:
       supervisor -> product_agent
       supervisor -> order_agent
       supervisor -> refund_agent
4. Collect specialist replies.
5. Write one customer-facing answer.

The supervisor may call more than one specialist for a mixed question,
for example: cancel an order AND ask about a cheaper keyboard.
"""

from agents.base import BaseAgent
from messages import AgentMessage


class SupervisorAgent(BaseAgent):
    name = "supervisor"
    system_prompt = """
You are the Supervisor Agent for an ecommerce customer-management desk.
You do not look up shop data yourself. You delegate.

Available specialists:
- product_agent: catalog, price, stock, restock dates
- order_agent: order status, tracking, customer orders, cancellation
- refund_agent: refund eligibility and creating refunds

Rules:
- For a product question, call ask_product_agent.
- For an order status or cancellation question, call ask_order_agent.
- For a refund or return question, call ask_refund_agent.
- For a mixed question, call every specialist you need, then combine the facts.
- Never invent order ids, prices, stock, or refund decisions.
- After specialists reply, write a polite final answer for the customer.
""".strip()

    def __init__(self, hub):
        super().__init__(hub=hub)
        self.conversation_id = "conv-1"

    def tools(self):
        return [
            self._delegate_tool(
                "ask_product_agent",
                "Send a product question to the Product Agent.",
            ),
            self._delegate_tool(
                "ask_order_agent",
                "Send an order question to the Order Agent.",
            ),
            self._delegate_tool(
                "ask_refund_agent",
                "Send a refund question to the Refund Agent.",
            ),
        ]

    def _delegate_tool(self, name, description):
        return {
            "type": "function",
            "function": {
                "name": name,
                "description": description,
                "parameters": {
                    "type": "object",
                    "properties": {
                        "question": {
                            "type": "string",
                            "description": "The exact question or task for that specialist.",
                        }
                    },
                    "required": ["question"],
                },
            },
        }

    def run_tool(self, tool_name, arguments):
        mapping = {
            "ask_product_agent": "product_agent",
            "ask_order_agent": "order_agent",
            "ask_refund_agent": "refund_agent",
        }
        receiver = mapping.get(tool_name)
        if not receiver:
            return f"Unknown tool: {tool_name}"
        return self._delegate(receiver, arguments.get("question", ""))

    def _delegate(self, receiver, question):
        """
        Supervisor-to-specialist communication.

        The supervisor wraps the task in an AgentMessage and sends it
        through the hub. The specialist's reply content comes back here
        as a tool result, and the supervisor LLM continues.
        """
        request = AgentMessage(
            sender=self.name,
            receiver=receiver,
            content=question,
            message_type="request",
            conversation_id=self.conversation_id,
        )
        reply = self.hub.send(request)
        return reply.content

    def handle_customer_message(self, user_text, conversation_id):
        """
        Public entry point for one hardcoded customer message.

        USER -> SUPERVISOR is printed by main.py.
        SUPERVISOR -> SPECIALIST hops are printed by the hub.
        """
        self.conversation_id = conversation_id
        self.hub.start_turn()
        return self.think(
            "Customer message:\n"
            f"{user_text}\n\n"
            "Delegate to the right specialist agents, then answer the customer."
        )
