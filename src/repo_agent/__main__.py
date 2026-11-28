"""Entry point: uv run python -m repo_agent "your question" """
import sys

from repo_agent.agent import run_agent

question = " ".join(sys.argv[1:]) or "What does this project do?"
print(run_agent(question))
