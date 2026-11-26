"""Exercise 3: LLMs are non-deterministic. Same prompt, 5 runs, two temperatures."""
import httpx

PROMPT = "Name a single creative name for a Go library that parses YAML. Reply with just the name."

def ask(options: dict) -> str:
    data = httpx.post(
        "http://localhost:11434/api/chat",
        json={
            "model": "qwen3:8b",
            "messages": [{"role": "user", "content": PROMPT}],
            "stream": False,
            "think": False,
            "options": options,
        },
        timeout=300,
    ).json()
    return data["message"]["content"].strip()

for label, options in [
    ("temperature=1.0", {"temperature": 1.0}),
    ("temperature=0 + seed", {"temperature": 0, "seed": 42}),
]:
    print(f"--- {label} ---")
    for i in range(5):
        print(f"  run {i + 1}: {ask(options)}")
