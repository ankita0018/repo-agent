"""The agent loop. YOU write this part."""
import os

import httpx

from repo_agent.mcp import connect_github
from repo_agent.retrieval import retrieve
from repo_agent.tools import MAX_OUTPUT, ROOT, TOOLS, run_tool

URL = "http://localhost:11434/api/chat"
MODEL = "qwen3:8b"
MAX_STEPS = 10  # safety limit so a confused model can't loop forever

# Context management. Small numbers on purpose, so you can watch it happen.
CONTEXT_WINDOW = 8192   # tell Ollama explicitly; its silent default was 4096
CLEAR_AT = 3000         # tokens: above this, clear old tool results
COMPACT_AT = 5000       # tokens: above this, summarize the whole history
KEEP_RECENT = 2         # tool results to keep untouched when clearing
RAG = True              # put the most relevant repo chunks in front of the model before it starts

# Sub-agents: a fresh run_agent with its own empty context. Only its final answer comes back.
READ_ONLY_TOOLS = [t for t in TOOLS if t["function"]["name"] != "run_command"]  # sub-agents can only read
DELEGATE_TOOL = {
    "type": "function",
    "function": {
        "name": "delegate",
        "description": "Hand a research task to a sub-agent. It starts with an EMPTY context (it knows nothing "
                       "about this conversation), can only list and read files, and returns a short answer. "
                       "Use it for tasks that need reading many files. Describe the task completely.",
        "parameters": {
            "type": "object",
            "properties": {"task": {"type": "string", "description": "The complete, self-contained task"}},
            "required": ["task"],
        },
    },
}
# MCP: tools from an outside server. We didn't write them; we just ask the server what it has.
GITHUB = connect_github()  # started once
MCP_TOOLS = GITHUB.list_tools() if GITHUB else []
MCP_NAMES = {t["function"]["name"] for t in MCP_TOOLS}

MAIN_TOOLS = TOOLS + [DELEGATE_TOOL] + MCP_TOOLS  # only the main agent can delegate or use MCP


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
    """AGENTS.md = this agent's CLAUDE.md: project rules loaded into every run."""
    try:
        with open(os.path.join(ROOT, "AGENTS.md")) as f:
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
    fresh = [m for m in messages if m["role"] == "system"]  # keep AGENTS.md rules
    fresh.append({"role": "user", "content": question})     # pinned original question
    fresh.append({"role": "user", "content": "Summary of your earlier work:\n" + summary["content"]})
    return fresh


def run_agent(question: str, tools: list = MAIN_TOOLS, who: str = "main", files_read: list | None = None) -> str:
    """who = "main" or "sub", just for the printed log (and to stop sub-agents from delegating).
    files_read: if given, every file this run successfully reads gets added to it."""
    messages = []
    if rules := load_agent_md():
        messages.append({"role": "system", "content": rules})  # always first, like CLAUDE.md
    messages.append({"role": "user", "content": question})
    if RAG and who == "main":
        # Classic RAG: the harness searches first, so the model starts with evidence in front of it.
        chunks = retrieve(question)
        print(f"  [rag] retrieved: {[c.splitlines()[0] for _, c in chunks]}")
        messages.append({"role": "user", "content": "Possibly relevant parts of the repository "
                         "(found automatically; they may be incomplete or off-topic, so read more if needed):\n\n"
                         + "\n\n---\n\n".join(c for _, c in chunks)})

    for step in range(MAX_STEPS):
        # 1. Ask the model what to do next, and remember its reply.
        reply, tokens = chat(messages, tools)
        print(f"  [{who} step {step + 1}] context: {tokens} tokens across {len(messages)} messages")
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
            if name == "delegate" and who == "main":
                print(f"           >> delegating to sub-agent: {args.get('task')!r}")
                # Like starting a goroutine and waiting for its result: same loop, fresh messages.
                files = []
                answer = run_agent(args.get("task", ""), tools=READ_ONLY_TOOLS, who="    sub", files_read=files)
                # Don't trust the sub-agent to say what it read: the harness saw every call.
                result = f"{answer}\n\n[harness: the sub-agent actually read {len(files)} file(s): {', '.join(files) or 'none'}]"
                print(f"           << sub-agent done, read {len(files)} file(s)")
            elif name in MCP_NAMES and who == "main":
                result = GITHUB.call(name, args)[:MAX_OUTPUT]  # forwarded to the MCP server
            else:
                result = run_tool(name, args)
                if name == "read_file" and files_read is not None and not result.startswith(("blocked", "ignored", "error")):
                    files_read.append(args.get("path"))
            print(f"           {name}({args}) -> {len(result)} chars")
            messages.append({"role": "tool", "content": result, "tool_name": name})

        # 4. Loop back: the model now sees the results and decides again.

    return f"Stopped after {MAX_STEPS} steps without a final answer."
