"""The agent loop. YOU write this part."""
import os

import httpx

from repo_agent.tools import ROOT, TOOLS, run_tool

URL = "http://localhost:11434/api/chat"
MODEL = "qwen3:8b"
MAX_STEPS = 10  # safety limit so a confused model can't loop forever

# Context management. Small numbers on purpose, so you can watch it happen.
CONTEXT_WINDOW = 8192   # tell Ollama explicitly; its silent default was 4096
CLEAR_AT = 3000         # tokens: above this, clear old tool results
COMPACT_AT = 5000       # tokens: above this, summarize the whole history
KEEP_RECENT = 2         # tool results to keep untouched when clearing


def chat(messages: list, tools: list | None = TOOLS) -> tuple[dict, int]:
    """One model call: send the whole conversation, get back (assistant message, input tokens).
    Returning two values works like Go's `func chat(...) (Message, int)`."""
    resp = httpx.post(
        URL,
        json={
            "model": MODEL,
            "messages": messages,
            "tools": tools or [],
            "stream": False,
            "think": False,
            "options": {"num_ctx": CONTEXT_WINDOW},
        },
        timeout=300,
    )
    data = resp.json()
    return data["message"], data["prompt_eval_count"]


def load_agent_md() -> str | None:
    """AGENT.md = this agent's CLAUDE.md: project rules loaded into every run."""
    try:
        with open(os.path.join(ROOT, "AGENT.md")) as f:
            return f.read()
    except FileNotFoundError:
        return None


def clear_old_tool_results(messages: list) -> None:
    """Fix 1 (cheap): blank out old tool outputs, keep the most recent few.
    The assistant's tool_call messages stay, so the model still knows WHAT it read."""
    tool_msgs = [m for m in messages if m["role"] == "tool"]
    for m in tool_msgs[:-KEEP_RECENT]:  # all except the last KEEP_RECENT
        m["content"] = "[cleared to save context: re-read the file if you need it again]"


def compact(messages: list, question: str) -> list:
    """Fix 2 (smart): ask the model to summarize the work so far, then restart from that summary.
    The original question is pinned, so it can never be lost."""
    request = messages + [{
        "role": "user",
        "content": "Summarize your progress so far for your own future use: what you found "
                   "(with key facts and exact quotes needed for the answer), which files you read, "
                   "and what is left to do. Be brief.",
    }]
    summary, _ = chat(request, tools=None)  # no tools: we want text, not actions
    fresh = [m for m in messages if m["role"] == "system"]  # keep AGENT.md rules
    fresh.append({"role": "user", "content": question})     # pinned original question
    fresh.append({"role": "user", "content": "Summary of your earlier work:\n" + summary["content"]})
    return fresh


def run_agent(question: str) -> str:
    messages = []
    if rules := load_agent_md():
        messages.append({"role": "system", "content": rules})  # always first, like CLAUDE.md
    messages.append({"role": "user", "content": question})

    for step in range(MAX_STEPS):
        # 1. Ask the model what to do next, and remember its reply.
        reply, tokens = chat(messages)
        print(f"  [step {step + 1}] context: {tokens} tokens across {len(messages)} messages")
        messages.append(reply)

        if tokens > COMPACT_AT:
            messages = compact(messages[:-1], question)  # drop the reply; redo this step from the summary
            print(f"           >> compacted: history replaced by a summary ({len(messages)} messages)")
            continue
        if tokens > CLEAR_AT:
            clear_old_tool_results(messages)
            print(f"           >> cleared old tool results (kept last {KEEP_RECENT})")

        # 2. No tool requests means the model has its answer: we're done.
        tool_calls = reply.get("tool_calls") or []
        if not tool_calls:
            return reply["content"]

        # 3. Otherwise, run each tool it asked for and add the results.
        for call in tool_calls:
            name = call["function"]["name"]
            args = call["function"]["arguments"]
            result = run_tool(name, args)
            print(f"           {name}({args}) -> {len(result)} chars")
            messages.append({"role": "tool", "content": result, "tool_name": name})

        # 4. Loop back: the model now sees the results and decides again.

    return f"Stopped after {MAX_STEPS} steps without a final answer."
