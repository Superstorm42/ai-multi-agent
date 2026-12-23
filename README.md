# Ecommerce Multi-Agent Customer Desk

A small learning project that shows how **multiple AI agents communicate** using raw Python. There is no LangChain, CrewAI, AutoGen, or other agent framework.

The shop desk has four agents:

| Agent | Role |
| --- | --- |
| **Supervisor** | Receives every customer message, decides who should help, and writes the final reply |
| **Order Agent** | Order status, tracking, customer orders, cancellation |
| **Product Agent** | Catalog search, price, stock, restock dates |
| **Refund Agent** | Refund eligibility and refund records |

The model is **OpenAI `gpt-4o-mini`**. The API key is read from `OPENAI_API_KEY` in `.env`.

## What you will learn

- How a supervisor routes work to specialist agents
- How agents exchange structured messages instead of calling each other directly
- How a specialist can ask another specialist for facts (refund → order)
- How a hand-written tool-calling loop works with the OpenAI Chat Completions API

## Project layout

```text
nice-agent/
  main.py                 # hardcoded customer messages and demo runner
  hub.py                  # CommunicationHub: delivers messages between agents
  messages.py             # AgentMessage protocol
  llm.py                  # OpenAI gpt-4o-mini helper
  shop_data.py            # in-memory products, orders, refunds
  agents/
    base.py               # shared tool-calling loop
    supervisor.py         # routes customer requests
    order_agent.py
    product_agent.py
    refund_agent.py
  requirements.txt
  .env.example
  README.md
```

## Setup

1. Create and activate a virtual environment if you do not already have one:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

2. Install dependencies:

```powershell
pip install -r requirements.txt
```

3. Put your key in `.env`:

```text
OPENAI_API_KEY=your_real_key_here
```

4. Run the demo:

```powershell
python main.py
```

Customer messages are hardcoded in `main.py`. The program prints a communication trace for each message, then the supervisor's final answer.

## How communication works

Agents never share a hidden conversation. They send an `AgentMessage`:

```text
sender, receiver, message_type, content, conversation_id
```

The `CommunicationHub` is the only delivery path. It logs every hop.

### 1. Customer to supervisor

`main.py` sends each hardcoded string only to the supervisor:

```text
USER -> SUPERVISOR
```

### 2. Supervisor to specialist

The supervisor LLM does not read shop data. It calls delegate tools:

- `ask_product_agent`
- `ask_order_agent`
- `ask_refund_agent`

Each tool builds a request message and sends it through the hub:

```text
SUPERVISOR -> PRODUCT_AGENT   (request)
PRODUCT_AGENT -> SUPERVISOR   (response)
```

### 3. Specialist to specialist

A refund decision needs order facts. The Refund Agent uses `ask_order_agent()`, which sends a hub message:

```text
USER -> SUPERVISOR
SUPERVISOR -> REFUND_AGENT
REFUND_AGENT -> ORDER_AGENT
ORDER_AGENT -> REFUND_AGENT
REFUND_AGENT -> SUPERVISOR
SUPERVISOR -> USER
```

The Refund Agent does not import the Order Agent. It only knows the hub and the message format.

### 4. Inside one agent

Each agent runs the same private loop in `agents/base.py`:

1. Send the task plus tool schemas to `gpt-4o-mini`
2. If the model returns `tool_calls`, Python runs those tools
3. Tool results go back to the model
4. When the model returns text, that text becomes the agent's reply message

Other agents see only the final reply, not the internal tool calls. The demo still prints tool names so you can follow the work.

## Hardcoded demo messages

1. Product question: wireless products and stock → Product Agent
2. Order question: status of `ORD-1002` → Order Agent
3. Refund question: damaged headphones on `ORD-1001` → Refund Agent, which asks Order Agent
4. Stock question: laptop stand restock date → Product Agent
5. Mixed question: cancel `ORD-1003`, refund, and find a cheaper keyboard → Order, Refund, and Product agents

## Sample shop data

**Products:** Wireless Headphones (`P101`), USB-C Cable (`P102`), Laptop Stand (`P103`, out of stock), Mechanical Keyboard (`P104`), Budget Keyboard (`P105`)

**Orders:**

- `ORD-1001` — Amina Rahman, headphones, delivered
- `ORD-1002` — Amina Rahman, cables, shipped
- `ORD-1003` — Karim Hossain, mechanical keyboard, processing

**Refunds:** `REF-501` is already under review for `ORD-1001`

## Design notes

- This is a teaching project. Data lives in Python dictionaries and resets when the program exits.
- A hop limit in the hub stops agents from talking forever.
- The supervisor is allowed to call more than one specialist for a mixed question.
- Keep `OPENAI_API_KEY` in `.env`. Do not commit that file.
