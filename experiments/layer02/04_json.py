"""Exercise 4: structured output. Force the model to answer in a JSON schema your code can trust."""
import json
import httpx

ISSUE = """Title: App crashes when uploading files larger than 2GB
Body: Every time I upload a big video the server returns 500 and the pod restarts.
Logs show 'OOMKilled'. Started after v2.3 release. Blocking our customer demo on Friday!"""

SCHEMA = {
    "type": "object",
    "properties": {
        "label": {"type": "string", "enum": ["bug", "feature", "question", "docs"]},
        "priority": {"type": "string", "enum": ["p0", "p1", "p2", "p3"]},
        "summary": {"type": "string"},
    },
    "required": ["label", "priority", "summary"],
}

data = httpx.post(
    "http://localhost:11434/api/chat",
    json={
        "model": "qwen3:8b",
        "messages": [{"role": "user", "content": f"Triage this GitHub issue.\n\n{ISSUE}"}],
        "stream": False,
        "think": False,
        # "format": SCHEMA,  # constrained decoding: the model can only emit tokens that fit the schema
    },
    timeout=300,
).json()

# triage = json.loads(data["message"]["content"])  # like json.Unmarshal into a map
print(data)
# print("priority is:", triage["priority"])
