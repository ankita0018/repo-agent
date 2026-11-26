"""Exercise 1: one raw HTTP call to a local model. Look at the full response JSON."""
import json
import httpx

resp = httpx.post(
    "http://localhost:11434/api/chat",
    json={
        "model": "qwen3:8b",
        "messages": [{"role": "user", "content": "Explain a goroutine in one sentence."}],
        "stream": False,
        "think": False
    },
    timeout=300,
)
resp.raise_for_status()  # like checking `if err != nil` on the HTTP status
data = resp.json()       # parsed JSON -> Python dict (think map[string]any)

print(json.dumps(data, indent=2))
