"""Exercise 2: tokens are not words. Same meaning, very different token counts."""
import httpx

TEXTS = {
    "english": "The quick brown fox jumps over the lazy dog because it wants to reach the river before sunset.",
    "hindi": "तेज़ भूरी लोमड़ी आलसी कुत्ते के ऊपर से कूदती है क्योंकि वह सूर्यास्त से पहले नदी तक पहुँचना चाहती है।",
    "go_code": 'func main() {\n\tfor i := 0; i < 10; i++ {\n\t\tfmt.Println("hello", i)\n\t}\n}',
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
