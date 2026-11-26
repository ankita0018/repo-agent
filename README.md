# Repo Agent

An AI agent that answers questions about a codebase, triages issues and
reviews PRs — built from scratch as a hands-on way to learn the LLM stack:
agents → evals → retrieval → local models → fine-tuning → GPUs.

Learning notes for each layer live in [`notes/`](notes/).

## Tech Stack

- Python 3.12+
- uv for Python package and dependency management

## Getting Started

### Prerequisites

- Python 3.12+
- uv

### Installation

Clone the repository:

    git clone https://github.com/ankita0018/repo-agent.git
    cd repo-agent

Install dependencies:

    uv sync

## Roadmap

- [ ] **1. Using agents**: work with Claude Code, observe how a harness behaves
- [ ] **2. Raw model APIs**: tokens, sampling, structured output, tool calls, cost
- [ ] **3. Agent from scratch**: loop, tools, permissions, context compaction, sub-agents, MCP
- [ ] **4. Evals**: error analysis, test set, code checks + LLM-as-judge
- [ ] **5. Retrieval**: embeddings vs. BM25 vs. agentic grep over repo docs/issues
- [ ] **6. Local & open models**: Ollama/MLX, quantization, vLLM on a rented GPU
- [ ] **7. Inside the model**: build a tiny GPT, inspect tokenizer & logits
- [ ] **8. Post-training**: LoRA SFT, DPO, GRPO on a narrow subtask
- [ ] **9. GPUs & systems**: roofline, a Triton kernel, multi-GPU training
- [ ] **10. Frontier**: interpretability, red-teaming my own agent

## Usage

    cp .env.example .env   # add your ANTHROPIC_API_KEY
    uv run repo-agent

## Security

- Never commit API keys, tokens, or passwords.
- Store secrets in environment variables.
- Keep .env files out of version control.
- Use .env.example for placeholders only.

## License

MIT
