"""Exercise 2: tokens are not words. Same meaning, very different token counts."""
import httpx

TEXTS = {
    "english": "",
    "hindi": "",
    "go_code": "",
}

for name, text in TEXTS.items():
    data = httpx.post(
        "http://localhost:11434/api/chat",
        json={
            "model": "qwen3:8b",
            "messages": [{"role": "user", "content": text}],
            "stream": False,
            "think": False,
            "options": {"num_predict": 1},  # generate just 1 token: we only want the input count
        },
        timeout=300,
    ).json()
    words = len(text.split())
    tokens = data["prompt_eval_count"]
    print(f"{name:8}  chars={len(text):4}  words={words:3}  input_tokens={tokens}")

print("\nNote: input_tokens includes the chat template wrapping your message.")
print("Try: send an empty string to see how many tokens the template alone costs.")
