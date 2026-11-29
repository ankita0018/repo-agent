# Repo Agent

An AI agent that answers questions about a codebase, triages issues and
reviews PRs — built from scratch as a hands-on way to learn the LLM stack:
agents → evals → retrieval → local models → fine-tuning → GPUs.

Design: [`docs/DESIGN.md`](docs/DESIGN.md). Learning notes: [`notes/`](notes/).

## Tech Stack

- Python 3.12+ and uv
- Ollama with `qwen3:8b`, running locally
- `httpx`, with no agent framework
- macOS `sandbox-exec` for shell commands

## Getting Started

### Prerequisites

- Python 3.12+
- uv
- [Ollama](https://ollama.com), then `ollama pull qwen3:8b`
- macOS

### Installation

Clone the repository:

    git clone https://github.com/ankita0018/repo-agent.git
    cd repo-agent

Install dependencies:

    uv sync

## Roadmap

- [x] **1. Using agents**: work with Claude Code, observe how a harness behaves
- [x] **2. Raw model APIs**: tokens, sampling, structured output, tool calls, cost
- [ ] **3. Agent from scratch**: loop, tools, permissions, context compaction, sub-agents, MCP
- [ ] **4. Evals**: error analysis, test set, code checks + LLM-as-judge
- [ ] **5. Retrieval**: embeddings vs. BM25 vs. agentic grep over repo docs/issues
- [ ] **6. Local & open models**: Ollama/MLX, quantization, vLLM on a rented GPU
- [ ] **7. Inside the model**: build a tiny GPT, inspect tokenizer & logits
- [ ] **8. Post-training**: LoRA SFT, DPO, GRPO on a narrow subtask
- [ ] **9. GPUs & systems**: roofline, a Triton kernel, multi-GPU training
- [ ] **10. Frontier**: interpretability, red-teaming my own agent

## Usage

From the repo root:

    uv run python -m repo_agent "What does this project do?"

Shell commands ask for a y/n, unless they're safe read-only ones. All of them run sandboxed.

## Security

- Never commit API keys, tokens, or passwords.
- Store secrets in environment variables.
- Keep .env files out of version control.
- Use .env.example for placeholders only.

## License

MIT
