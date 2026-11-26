"""Exercise 5: streaming. Measure time-to-first-token (TTFT) vs total time."""
import json
import time
import httpx

start = time.perf_counter()
first_token_at = None

# Ollama streams NDJSON: one JSON object per line, like reading a Kafka topic message by message.
with httpx.stream(
    "POST",
    "http://localhost:11434/api/chat",
    json={
        "model": "qwen3:8b",
        "messages": [{"role": "user", "content": "Explain Kafka consumer groups in 4 sentences."}],
        "stream": True,
        "think": False,
    },
    timeout=300,
) as resp:
    for line in resp.iter_lines():
        chunk = json.loads(line)
        piece = chunk["message"]["content"]
        if piece and first_token_at is None:
            first_token_at = time.perf_counter()
        print(piece, end="", flush=True)
        if chunk["done"]:
            final = chunk

total = time.perf_counter() - start
out_tokens = final["eval_count"]
gen_seconds = final["eval_duration"] / 1e9  # Ollama reports nanoseconds

print(f"\n\nTTFT:          {first_token_at - start:.2f}s")
print(f"total:         {total:.2f}s")
print(f"output tokens: {out_tokens}  ->  {out_tokens / gen_seconds:.1f} tokens/sec")
