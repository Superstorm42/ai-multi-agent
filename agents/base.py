"""
BaseAgent: shared tool-calling loop for every specialist.

Each specialist:
1. Receives an AgentMessage from the hub.
2. Talks to gpt-4o-mini with its own system prompt and tools.
3. If the model requests a tool, Python runs that tool and sends the
   result back to the model.
4. When the model writes a final answer, the agent wraps it in a
   response AgentMessage and returns it to whoever asked.

The supervisor uses the same loop, but its "tools" are other agents.
"""

import json

from llm import chat_with_tools, parse_tool_arguments
from messages import AgentMessage


class BaseAgent:
    name = "base_agent"
    system_prompt = "You are a helpful assistant."
    max_tool_rounds = 6

    def __init__(self, hub=None):
        # Specialists keep a reference to the hub so a tool can send a
        # message to another agent. The hub is the communication channel.
        self.hub = hub

    def tools(self):
        """Override in each agent. Return OpenAI tool schemas."""
        return []

    def run_tool(self, tool_name, arguments):
        """Override in each agent. Execute one tool and return a string."""
        raise NotImplementedError(f"{self.name} cannot run tool {tool_name}")

    def handle(self, message: AgentMessage) -> AgentMessage:
        """
        Entry point used by the CommunicationHub.

        The incoming message is turned into a user prompt for this agent's
        private LLM conversation. Other agents never see this agent's
        internal tool calls. They only see the final response message.
        """
        prompt = (
            f"You received a {message.message_type} from {message.sender}.\n"
            f"Conversation id: {message.conversation_id}\n\n"
            f"{message.content}\n\n"
            "Use your tools when you need shop data. "
            "Reply with a clear factual answer the other agent or supervisor can use."
        )
        answer = self.think(prompt)
        return AgentMessage(
            sender=self.name,
            receiver=message.sender,
            content=answer,
            message_type="response",
            conversation_id=message.conversation_id,
        )

    def think(self, user_text):
        """
        Hand-written ReAct / tool-calling loop.

        Round trip:
          agent -> model
          model -> tool_calls (optional)
          agent runs tools in Python
          agent -> model with tool results
          model -> final text
        """
        messages = [
            {"role": "system", "content": self.system_prompt},
            {"role": "user", "content": user_text},
        ]
        tools = self.tools()

        for _ in range(self.max_tool_rounds):
            assistant_message = chat_with_tools(messages, tools=tools or None)

            # No tool call means the model is done talking.
            if not assistant_message.tool_calls:
                return (assistant_message.content or "").strip()

            # Keep the assistant tool-call message in history, then add
            # one tool result message per call. The model needs both.
            messages.append(
                {
                    "role": "assistant",
                    "content": assistant_message.content,
                    "tool_calls": [
                        {
                            "id": call.id,
                            "type": "function",
                            "function": {
                                "name": call.function.name,
                                "arguments": call.function.arguments,
                            },
                        }
                        for call in assistant_message.tool_calls
                    ],
                }
            )

            for call in assistant_message.tool_calls:
                tool_name = call.function.name
                arguments = parse_tool_arguments(call.function.arguments)
                print(f"    · {self.name} tool: {tool_name}({json.dumps(arguments)})")
                try:
                    result = self.run_tool(tool_name, arguments)
                except Exception as exc:
                    result = f"Tool error: {exc}"

                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": call.id,
                        "content": str(result),
                    }
                )

        return "I could not finish this request within the tool-call limit."
