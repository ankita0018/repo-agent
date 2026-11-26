# Layer 2: Talking to models directly

Local model: `qwen3:8b` via Ollama. Scripts are in `experiments/layer02/`.

For each exercise: **Predicted** → **Actually happened** → **Learned**

## Ex 1: Hello

- Predicted:
- Actually happened:
- Learned: when i turn off the thinking, we use less tokens

## Ex 2: Tokens

- Predicted:
- Actually happened:
- Learned: different language and different text has different token usage. the template itself costs some

## Ex 3: Temperature & seed

- Predicted:
- Actually happened: did not quite understand the temperature stuff
- Learned: temperature doesn't add creativity. It adds randomness. A little randomness feels creative; a lot destroys the model's judgment.

## Ex 4: Structured output

- Predicted:
- Actually happened:
- Learned: structured o/p makes llm answers usable by code, but not trustworthy. most of what llm says is what it is fed

## Ex 5: Streaming

- Predicted:
- Actually happened: learned how fast my machine generates text (tokens/sec)
- Learned:
  - Streaming doesn't make the model faster, it makes it *feel* faster. Users notice time-to-first-token (TTFT), not total time.
  - Two phases: **prefill** reads the whole prompt in parallel (fast, sets TTFT); **decode** writes one token at a time (slow, sets total time). That's why output tokens cost ~5× more on paid APIs.
  - Total time ≈ TTFT + (output tokens ÷ tokens/sec). Shorter answers = faster agent; "be concise" is a speed optimisation.

## Ex 6: Tool call

- Predicted:
- Actually happened:
- Learned: replacing `messages` (`=`) instead of appending erased the model's own tool request, so it lost track and returned an empty answer; every message has to stay in order, because the list is the model's only memory.

## Biggest surprises

- same thing in different languages cost different amount of tokens
