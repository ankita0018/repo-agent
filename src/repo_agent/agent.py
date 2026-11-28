"""The agent loop. YOU write this part."""
import json
import httpx

from repo_agent.tools import TOOLS, run_tool

URL = "http://localhost:11434/api/chat"
MODEL = "qwen3:8b"
MAX_STEPS = 10  # safety limit so a confused model can't loop forever


def chat(messages: list) -> dict:
    """One model call: send the whole conversation, get back one assistant message."""
    resp = httpx.post(
        URL,
        json={"model": MODEL, "messages": messages, "tools": TOOLS, "stream": False, "think": False},
        timeout=300,
    )
    return resp.json()["message"]


def run_agent(question: str) -> str:
    messages = [{"role": "user", "content": question}]

    for step in range(MAX_STEPS):
        # 1. Ask the model what to do next, and remember its reply.
        reply = chat(messages)
        messages.append(reply)

        # 2. No tool requests means the model has its answer: we're done.
        tool_calls = reply.get("tool_calls") or []
        if not tool_calls:
            return reply["content"]

        # 3. Otherwise, run each tool it asked for and add the results.
        for call in tool_calls:
            name = call["function"]["name"]
            args = call["function"]["arguments"]
            result = run_tool(name, args)
            print(f"  [step {step + 1}] {name}({args}) -> {len(result)} chars")
            messages.append({"role": "tool", "content": result, "tool_name": name})

        # 4. Loop back: the model now sees the results and decides again.

    return f"Stopped after {MAX_STEPS} steps without a final answer."
