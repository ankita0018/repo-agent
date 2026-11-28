"""Tools the agent can use. Each tool = a schema (for the model) + a Python function (for us).

Permissions live HERE, in code, not in the prompt:
  level 1, hard block: paths outside the repo, and secret files
  level 2, ask first:  run_command needs a y/n from the user
  level 3, auto-allow: listing and reading normal repo files
"""
import fnmatch
import os
import subprocess

ROOT = os.path.realpath(os.getcwd())  # the repo the agent was started in
SECRET_PATTERNS = [".env", ".env.*", "*.key", "*.pem", "id_rsa*", "credentials*"]
ALLOWED_SECRET_NAMES = {".env.example"}  # placeholders only, safe to read
MAX_OUTPUT = 10_000  # chars; long outputs eat the context window

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "list_files",
            "description": "List files and folders inside a directory of the repository.",
            "parameters": {
                "type": "object",
                "properties": {"path": {"type": "string", "description": "Directory relative to repo root, e.g. '.' or 'notes'"}},
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Read a text file from the repository and return its contents.",
            "parameters": {
                "type": "object",
                "properties": {"path": {"type": "string", "description": "File path relative to repo root"}},
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "run_command",
            "description": "Run a shell command in the repository root, e.g. 'git log --oneline -5' or 'grep -rn TODO src'. The user must approve each command.",
            "parameters": {
                "type": "object",
                "properties": {"command": {"type": "string", "description": "The shell command to run"}},
                "required": ["command"],
            },
        },
    },
]


# ---------- level 1: hard blocks ----------

def check_path(path: str) -> str | None:
    """Return an error message if the path is forbidden, or None if it's fine.
    (Like a Go func returning error: None == nil.)"""
    full = os.path.realpath(os.path.join(ROOT, path))  # resolves '..' and symlinks
    if os.path.commonpath([ROOT, full]) != ROOT:
        return f"blocked: '{path}' is outside the repository"
    name = os.path.basename(full)
    if name not in ALLOWED_SECRET_NAMES and any(fnmatch.fnmatch(name, p) for p in SECRET_PATTERNS):
        return f"blocked: '{path}' may contain secrets"
    return None


def list_files(path: str) -> str:
    if err := check_path(path):  # `:=` assigns and tests in one go, like Go's `if err := f(); err != nil`
        return err
    try:
        full = os.path.join(ROOT, path)
        entries = sorted(e for e in os.listdir(full) if not e.startswith("."))
        return "\n".join(e + "/" if os.path.isdir(os.path.join(full, e)) else e for e in entries)
    except OSError as e:
        return f"error: {e}"


def read_file(path: str) -> str:
    if err := check_path(path):
        return err
    try:
        with open(os.path.join(ROOT, path)) as f:
            return f.read()[:MAX_OUTPUT]
    except OSError as e:
        return f"error: {e}"


# ---------- level 2: ask first ----------

def run_command(command: str) -> str:
    print(f"\n  The agent wants to run:  {command}")
    if input("  Allow? [y/N] ").strip().lower() != "y":
        return "denied: the user did not allow this command"
    try:
        done = subprocess.run(command, shell=True, cwd=ROOT, capture_output=True, text=True, timeout=30)
        return (done.stdout + done.stderr)[:MAX_OUTPUT] or "(no output)"
    except subprocess.TimeoutExpired:
        return "error: command timed out after 30s"


# Name -> function lookup, like map[string]func(...) string in Go.
FUNCTIONS = {"list_files": list_files, "read_file": read_file, "run_command": run_command}


def run_tool(name: str, args: dict) -> str:
    """Run the tool the model asked for and return its output as text."""
    if name not in FUNCTIONS:
        return f"error: unknown tool {name}"
    try:
        return FUNCTIONS[name](**args)  # **args unpacks {"path": "x"} into path="x"
    except TypeError as e:  # model sent wrong argument names
        return f"error: bad arguments: {e}"
