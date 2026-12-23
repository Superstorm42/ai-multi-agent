"""
Ecommerce shop customer management — multi-agent demo.

Run:
    python main.py

All customer messages are hardcoded below. There is no chat UI.
Watch the printed communication trace to see how agents talk.
"""

from agents import OrderAgent, ProductAgent, RefundAgent, SupervisorAgent
from hub import CommunicationHub


# Hardcoded customer messages. Each one is sent to the supervisor.
# Change or add strings here if you want to try a different conversation.
USER_MESSAGES = [
    "Hi, what wireless products do you sell and which ones are in stock?",
    "Can you check the status of order ORD-1002 for customer C001?",
    "I want a refund for order ORD-1001. The headphones arrived damaged.",
    "Is the laptop stand available, and if not, when will it be restocked?",
    "I placed order ORD-1003. Can I cancel it and get a refund? Also, do you have a cheaper keyboard?",
]


def build_team():
    """
    Wire the team together.

    The hub is created first. Specialists register on the hub so they
    can receive messages. The supervisor keeps the hub so its delegate
    tools can send those messages.
    """
    hub = CommunicationHub()
    product_agent = ProductAgent(hub=hub)
    order_agent = OrderAgent(hub=hub)
    refund_agent = RefundAgent(hub=hub)

    hub.register(product_agent)
    hub.register(order_agent)
    hub.register(refund_agent)

    supervisor = SupervisorAgent(hub=hub)
    return supervisor


def main():
    print("Ecommerce multi-agent customer desk")
    print("Model: gpt-4o-mini")
    print("Agents: supervisor, order_agent, product_agent, refund_agent")
    print("=" * 72)

    supervisor = build_team()

    for index, user_text in enumerate(USER_MESSAGES, start=1):
        conversation_id = f"conv-{index}"
        print(f"\nCUSTOMER MESSAGE {index}")
        print(f"  USER -> SUPERVISOR (user): {user_text}")
        print("  Communication trace:")

        # Every user message goes only to the supervisor.
        # The supervisor then talks to specialists through the hub.
        final_answer = supervisor.handle_customer_message(user_text, conversation_id)

        print("  SUPERVISOR -> USER (final):")
        print(f"  {final_answer}")
        print("-" * 72)


if __name__ == "__main__":
    try:
        main()
    except RuntimeError as exc:
        print(f"\nCould not start the demo: {exc}")
