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
      run_command → allowlist or y/n → sandbox (Seatbelt) → proxy → github.com only
```

## Files

- `agent.py`: the loop, model calls, context management, sub-agents
- `tools.py`: the tools, path checks, ignore rules, command allowlist
- `sandbox.py`: the Seatbelt profile and the domain-filtering proxy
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

## Limits

- Runs on macOS only.
- A sub-agent can still skip work. The main agent can now see that it did, but it doesn't retry automatically.
- No `git push` from the sandbox.
- More in [`notes/TODO.md`](../notes/TODO.md).
