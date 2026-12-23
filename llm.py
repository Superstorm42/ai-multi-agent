"""
Thin OpenAI wrapper.

This project uses the official OpenAI Python client, not an agent
framework. Every agent calls chat_with_tools() and then runs its own
tool loop in plain Python.
"""

import json
import os

from dotenv import load_dotenv
from openai import OpenAI


load_dotenv()

MODEL = "gpt-4o-mini"


def get_client():
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError(
            "OPENAI_API_KEY is missing. Put it in the .env file, for example:\n"
            "OPENAI_API_KEY=sk-..."
        )
    return OpenAI(api_key=api_key)


def chat_with_tools(messages, tools=None, temperature=0.2):
    """
    Send one chat completion request.

    If tools are provided, the model may reply with tool_calls instead of
    a final text answer. The calling agent is responsible for executing
    those tools and sending the results back. That loop is written by
    hand in agents/base.py.
    """
    client = get_client()
    kwargs = {
        "model": MODEL,
        "messages": messages,
        "temperature": temperature,
    }
    if tools:
        kwargs["tools"] = tools
        kwargs["tool_choice"] = "auto"
    response = client.chat.completions.create(**kwargs)
    return response.choices[0].message


def parse_tool_arguments(raw_arguments):
    """Tool arguments arrive as a JSON string from the model."""
    if not raw_arguments:
        return {}
    return json.loads(raw_arguments)
