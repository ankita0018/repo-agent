# Design

## Flow

```
__main__.py → run_agent(question)
  loop, up to 10 steps:
    chat(messages) → Ollama (qwen3:8b)
    context too big? → clear old tool results, or compact into a summary
    no tool calls?   → return the answer
    tool calls:
      delegate(task) → run_agent(task) again, with fresh context and read-only tools
      list_files / read_file → check_path
      GitHub issue tools → MCP server (github-mcp-server)
      run_command → allowlist or y/n → sandbox (Seatbelt) → proxy → github.com only
```

## Files

- `agent.py`: the loop, model calls, context management, sub-agents
- `tools.py`: the tools, path checks, ignore rules, command allowlist
- `sandbox.py`: the Seatbelt profile and the domain-filtering proxy
- `mcp.py`: a small MCP client (JSON-RPC over stdin/stdout)
- `retrieval.py`: embedding search over the repo (RAG)
- `evals/`: eval questions and the runner (the agent can't read or write it)
- `AGENTS.md`: rules given to the agent as its system message
- `.agentignore`: files the agent can't see, on top of `.gitignore`
- `experiments/`: throwaway scripts from each layer

## Decisions

1. **No frameworks.** Plain HTTP to Ollama, so I see every message and token.
2. **Local model.** It's free. It's also weaker, so its mistakes are easy to spot.
3. **The model asks, code acts.** Every tool call goes through code I control.
4. **Permissions live in code, not the prompt.** Block, ask, or auto-allow.
5. **`num_ctx` is set to 8192.** Ollama's default of 4096 cut the history off without telling me.
6. **Clear first, compact second.** Clearing is cheap but forgets things. Compaction keeps more, but costs a model call.
7. **`.agentignore`.** I decide what the agent sees.
8. **OS sandbox over smarter allowlists.** Checking command text always leaks (`~`, `$VAR`, `grep -r`). The OS blocks the file itself. Anthropic and OpenAI do the same.
9. **Network only to GitHub,** through a proxy.
10. **No tokens in the sandbox.** Whatever can use a secret can read it, so `git push` doesn't work there yet.
11. **Sub-agents are read-only and one level deep.** The messy reading stays in their context. They can't spawn sub-agents of their own.
12. **Trust the harness, not the model.** The harness records which files a sub-agent really read and adds the list to its answer.
13. **MCP for outside tools, kept small.** GitHub's server runs read-only with only 3 tools, because each tool schema costs context. The token goes to the server process, never to the model or the sandbox.
14. **RAG before the loop.** The harness puts the 4 closest repo chunks in front of the model. A search tool alone didn't help (4/15), because the model rarely used it. RAG raised the eval from 4/15 to ~11/15.

## Limits

- Runs on macOS only.
- RAG always returns 4 chunks, even when nothing is relevant, so "it doesn't exist" answers are still weak.
- A sub-agent can still skip work. The main agent can now see that it did, but it doesn't retry automatically.
- No `git push` from the sandbox. Unhiding the Keychain would let any command read the token. Better fix: have the proxy add the token on the way out.
- The `*.pem` rule also hides `.venv/.../cacert.pem`, so Python HTTPS might break inside the sandbox.

## Ideas

- A `--file` flag to choose what goes into the context.
