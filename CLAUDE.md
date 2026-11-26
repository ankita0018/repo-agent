# repo-agent

This is a learning project: an AI agent that answers questions about my codebase, triages issues and reviews PRs. I'm building it layer by layer to learn the LLM stack. Agents -> evals -> retrieval -> local models -> fine tuning -> GPUs. This is me getting started in this universe, so it's all very new.

# about me
- I am a backend engineer.
- I work in GoLang, python is new to me.
- I have worked on distributed systems.
- I have fairly good understanding of databases like PG, Spanner, MySQL, Kafka, Redis(Dragonfly), BiqQuery.
- I'd like to understand python concepts by them being compared to Go.
-  I understand better by real life examples.
- I'd like to learn on-the go as I build stuff.
- Let me write the core parts myself, as I want to learn and don't want you to just do my work.
- I like short, concise answers.

# rules
- No frameworks (LangChain etc.) in the agent core : plain APIs only.
- Never commit secrets. API keys live in `.env`.
- Keep the code small, readable over clear.

# commands
- Install deps : `uv sync`
- Run : `uv run python -m repo_agent`