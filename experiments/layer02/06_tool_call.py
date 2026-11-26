"""Exercise 6: one tool call, by hand. This is the atom every agent is built from."""
import json
import httpx

URL = "http://localhost:11434/api/chat"
MODEL = "qwen3:8b"

TOOLS = [{
    "type": "function",
    "function": {
        "name": "read_file",
        "description": "Read a text file from the repository and return its contents.",
        "parameters": {
            "type": "object",
            "properties": {"path": {"type": "string", "description": "Path relative to repo root"}},
            "required": ["path"],
        },
    },
}]

def read_file(path: str) -> str:
    try:
        with open(path) as f:  # `with` closes the file automatically, like `defer f.Close()`
            return f.read()
    except OSError as e:
        return f"error: {e}"

def chat(messages: list) -> dict:
    return httpx.post(
        URL,
        json={"model": MODEL, "messages": messages, "tools": TOOLS, "stream": False, "think": False},
        timeout=300,
    ).json()["message"]

messages = [{"role": "user", "content": "What does this project's notes say I learned about streaming?"}]
messages.append({"role": "user", "content": "Hint: the answer is in notes/layer-02.md"})

# Step 1: the model doesn't answer. It asks US to run a tool.
reply = chat(messages)
print("STEP 1 - model replied with:\n", json.dumps(reply, indent=2))
messages.append(reply)

# Step 2: WE run the tool (the model can't touch your disk) and send the result back.
for call in reply.get("tool_calls", []):
    args = call["function"]["arguments"]
    result = read_file(args["path"])
    print(f"\nSTEP 2 - ran read_file({args['path']!r}) -> {len(result)} chars")
    messages.append({"role": "tool", "content": result, "tool_name": "read_file"})

# Step 3: the model answers using the tool result.
reply = chat(messages)
print("\nSTEP 3 - final answer:\n", reply["content"])
print(f"\n(conversation is now {len(messages)} messages: that list IS the agent's memory)")
