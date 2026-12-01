"""Run every question through the agent and save answer + trace for reading.

Usage: uv run python evals/run.py
Commands that need a y/n are denied automatically (no keyboard), like in CI.
"""
import contextlib
import io
import json
import time

from repo_agent.agent import run_agent

questions = [json.loads(line) for line in open("evals/questions.jsonl")]
out_path = f"evals/runs/{time.strftime('%Y%m%d-%H%M%S')}.jsonl"

import os
os.makedirs("evals/runs", exist_ok=True)
with open(out_path, "w") as out:
    for q in questions:
        log = io.StringIO()
        start = time.time()
        with contextlib.redirect_stdout(log):  # capture the agent's printed trace
            answer = run_agent(q["question"])
        row = {**q, "answer": answer, "trace": log.getvalue(), "seconds": round(time.time() - start, 1)}
        out.write(json.dumps(row) + "\n")
        out.flush()
        print(f"[{q['id']:>2}] {row['seconds']:>5}s  {q['question']}")
print("saved", out_path)
