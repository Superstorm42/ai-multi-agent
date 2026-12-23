"""
Shared message format used by every agent.

Agents do not call each other's Python methods with raw strings.
They send an AgentMessage through the CommunicationHub. That is the
"communication protocol" of this project:

    sender      -> who is talking
    receiver    -> who should handle the message
    message_type-> request | response | user
    content     -> the actual text / facts
    conversation_id -> groups one customer question together

The hub logs every hop so you can see the conversation between agents.
"""

from dataclasses import dataclass, field
from datetime import datetime
from itertools import count


_message_ids = count(1)


@dataclass
class AgentMessage:
    sender: str
    receiver: str
    content: str
    message_type: str = "request"
    conversation_id: str = "conv-1"
    message_id: int = field(default_factory=lambda: next(_message_ids))
    created_at: str = field(default_factory=lambda: datetime.now().strftime("%H:%M:%S"))

    def short(self, limit=220):
        text = " ".join(self.content.split())
        if len(text) > limit:
            return text[: limit - 3] + "..."
        return text
