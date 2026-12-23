"""
CommunicationHub: the mailbox that connects the supervisor and specialists.

Why a hub exists
----------------
In a multi-agent system, agents need a clear way to talk. This hub:

1. Registers agents by name (order_agent, product_agent, refund_agent).
2. Delivers an AgentMessage to the receiver.
3. Prints a communication trace so you can watch the hops.
4. Stops runaway back-and-forth with a hop limit.

Typical refund conversation
---------------------------
USER            -> SUPERVISOR     "I want a refund for ORD-1001"
SUPERVISOR      -> REFUND_AGENT   request: handle this refund
REFUND_AGENT    -> ORDER_AGENT    request: send order details
ORDER_AGENT     -> REFUND_AGENT   response: order facts
REFUND_AGENT    -> SUPERVISOR     response: refund decision
SUPERVISOR      -> USER           final customer reply

The Refund Agent does not import Order Agent. It asks the hub to
deliver a message. That is agent-to-agent communication.
"""

from messages import AgentMessage


class CommunicationHub:
    def __init__(self, max_hops=16):
        self.agents = {}
        self.trace = []
        self.max_hops = max_hops
        self.hops_in_current_turn = 0

    def register(self, agent):
        """Make an agent reachable by its name."""
        self.agents[agent.name] = agent

    def start_turn(self):
        """Reset the hop counter at the start of each customer message."""
        self.hops_in_current_turn = 0

    def send(self, message: AgentMessage) -> AgentMessage:
        """
        Deliver one message and return the receiver's reply.

        This is the only doorway agents use to contact each other.
        """
        self.hops_in_current_turn += 1
        if self.hops_in_current_turn > self.max_hops:
            raise RuntimeError(
                "Communication hop limit reached. Agents were talking in a loop."
            )

        self._record(message)

        receiver = self.agents.get(message.receiver)
        if receiver is None:
            reply = AgentMessage(
                sender="hub",
                receiver=message.sender,
                content=f"Unknown agent '{message.receiver}'.",
                message_type="response",
                conversation_id=message.conversation_id,
            )
            self._record(reply)
            return reply

        # The receiver runs its own LLM + tool loop, then returns a reply.
        reply = receiver.handle(message)
        self._record(reply)
        return reply

    def _record(self, message: AgentMessage):
        self.trace.append(message)
        print(
            f"  [{message.created_at}] {message.sender} -> {message.receiver} "
            f"({message.message_type}): {message.short()}"
        )
