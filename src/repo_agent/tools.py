"""Tools the agent can use. Each tool = a schema (for the model) + a Python function (for us).

Permissions live HERE, in code, not in the prompt:
  level 1, hard block: paths outside the repo, secret files, and ignored files
           (built-in defaults + .gitignore + .agentignore)
  level 2, ask first:  run_command needs a y/n from the user
  level 3, auto-allow: listing and reading normal repo files
"""
import fnmatch
import os
import shlex
import subprocess

from repo_agent.sandbox import run_sandboxed

ROOT = os.path.realpath(os.getcwd())  # the repo the agent was started in
SECRET_PATTERNS = [".env", ".env.*", "*.key", "*.pem", "id_rsa*", "credentials*"]
ALLOWED_SECRET_NAMES = {".env.example"}  # placeholders only, safe to read
MAX_OUTPUT = 10_000  # chars; long outputs eat the context window
DEFAULT_IGNORES = [".git", ".venv", "__pycache__", "node_modules"]


def load_ignore_patterns() -> list[str]:
    """Defaults + .gitignore + .agentignore, one pattern per line, '#' starts a comment."""
    patterns = list(DEFAULT_IGNORES)
    for name in [".gitignore", ".agentignore"]:
        try:
            with open(os.path.join(ROOT, name)) as f:
                for line in f:
                    line = line.split("#")[0].strip()
                    if line:
                        patterns.append(line)
        except FileNotFoundError:
            pass  # file is optional
    return patterns


IGNORE_PATTERNS = load_ignore_patterns()  # read once at startup


def is_ignored(rel_path: str) -> bool:
    """Simplified .gitignore matching: a pattern matches the full path or any part of it.
    '!pattern' un-ignores. Later patterns win, like in git."""
    parts = rel_path.split(os.sep)
    ignored = False
    for pattern in IGNORE_PATTERNS:
        negate = pattern.startswith("!")
        p = pattern.lstrip("!").rstrip("/")
        if fnmatch.fnmatch(rel_path, p) or any(fnmatch.fnmatch(part, p) for part in parts):
            ignored = not negate
    return ignored

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "list_files",
            "description": "List files and folders inside a directory of the repository.",
            "parameters": {
                "type": "object",
                "properties": {"path": {"type": "string", "description": "Directory relative to repo root, e.g. '.' or 'src'"}},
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
            "name": "search",
            "description": "Search all repository files for text (case-insensitive) and return matching lines as 'path:line: text'. Use it to find where something is before guessing file paths.",
            "parameters": {
                "type": "object",
                "properties": {"query": {"type": "string", "description": "Text to look for, e.g. 'MAX_STEPS' or 'python'"}},
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "run_command",
            "description": "Run a shell command in the repository root, e.g. 'git log --oneline -5' or 'grep -rn TODO src'. The user must approve each command. Runs in a sandbox: no network except GitHub, no files outside the repo.",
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
    rel = os.path.relpath(full, ROOT)
    if rel != "." and is_ignored(rel):
        return f"ignored: '{path}' is excluded by .gitignore/.agentignore"
    name = os.path.basename(full)
    if name not in ALLOWED_SECRET_NAMES and any(fnmatch.fnmatch(name, p) for p in SECRET_PATTERNS):
        return f"blocked: '{path}' may contain secrets"
    return None


def list_files(path: str) -> str:
    if err := check_path(path):  # `:=` assigns and tests in one go, like Go's `if err := f(); err != nil`
        return err
    try:
        full = os.path.join(ROOT, path)
        rel_dir = os.path.relpath(os.path.realpath(full), ROOT)
        entries = sorted(
            e for e in os.listdir(full)
            if not e.startswith(".") and not is_ignored(os.path.normpath(os.path.join(rel_dir, e)))
        )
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


MAX_MATCHES = 30


def iter_repo_files():
    """Yield the relative path of every file the agent may read (same rules as read_file).
    A generator: like a Go func that sends on a channel, one path at a time."""
    for dirpath, dirnames, filenames in os.walk(ROOT):
        rel_dir = os.path.relpath(dirpath, ROOT)
        # Prune folders in place so os.walk never enters them (like filepath.SkipDir in Go).
        dirnames[:] = [d for d in dirnames if not d.startswith(".") and not is_ignored(os.path.normpath(os.path.join(rel_dir, d)))]
        for name in sorted(filenames):
            rel = os.path.normpath(os.path.join(rel_dir, name))
            if not name.startswith(".") and not check_path(rel):
                yield rel


def search(query: str) -> str:
    """Like `grep -rni`, but in Python, so it follows the same rules as read_file."""
    q = query.lower()
    matches = []
    for rel in iter_repo_files():
        try:
            with open(os.path.join(ROOT, rel), errors="ignore") as f:
                for n, line in enumerate(f, 1):
                    if q in line.lower():
                        matches.append(f"{rel}:{n}: {line.strip()[:200]}")
                        if len(matches) >= MAX_MATCHES:
                            return "\n".join(matches) + f"\n(stopped at {MAX_MATCHES} matches: use a more specific query)"
        except OSError:
            continue
    return "\n".join(matches) or f"no matches for '{query}'"

# ---------- level 2: ask first ----------

# Safe, read-only commands that run without asking. Matched on the first words.
ALLOWLIST = [
    ["git", "log"], ["git", "status"], ["git", "diff"], ["git", "show"],
    ["ls"], ["grep"], ["wc"], ["head"], ["cat"], ["pwd"],
]
# Characters the SHELL rewrites before running: chaining, pipes, redirects, substitution,
# variables ($HOME), home (~) and wildcards (.e* -> .env). Our check can't see what they become.
DANGEROUS = [";", "&", "|", ">", "<", "`", "$", "~", "*", "?", "[", "\n"]


def is_auto_allowed(command: str) -> bool:
    """True if the command is on the allowlist AND has no tricks in it."""
    if any(d in command for d in DANGEROUS):
        return False
    try:
        words = shlex.split(command)  # splits like a shell does: handles quotes
    except ValueError:  # unbalanced quotes etc.
        return False
    if not any(words[:len(allowed)] == allowed for allowed in ALLOWLIST):
        return False
    # File arguments must pass the same rules as read_file (no secrets, nothing outside the repo).
    file_args = [w for w in words[1:] if not w.startswith("-")]
    return all(check_path(a) is None for a in file_args)


def run_command(command: str) -> str:
    if is_auto_allowed(command):
        print(f"\n  auto-allowed:  {command}")
    else:
        print(f"\n  The agent wants to run:  {command}")
        try:
            answer = input("  Allow? [y/N] ")
        except EOFError:  # no keyboard attached (e.g. piped input): fail safe = deny
            answer = ""
        if answer.strip().lower() != "y":
            return "denied: the user did not allow this command"
    try:
        # Even approved commands run in the sandbox: the OS blocks secrets, files outside
        # the repo and non-GitHub network, whatever the command turns out to do.
        done = run_sandboxed(command, ROOT, timeout=30)
        return (done.stdout + done.stderr)[:MAX_OUTPUT] or "(no output)"
    except subprocess.TimeoutExpired:
        return "error: command timed out after 30s"


# Name -> function lookup, like map[string]func(...) string in Go.
FUNCTIONS = {"list_files": list_files, "read_file": read_file, "search": search, "run_command": run_command}


def run_tool(name: str, args: dict) -> str:
    """Run the tool the model asked for and return its output as text."""
    if name not in FUNCTIONS:
        return f"error: unknown tool {name}"
    try:
        return FUNCTIONS[name](**args)  # **args unpacks {"path": "x"} into path="x"
    except TypeError as e:  # model sent wrong argument names
        return f"error: bad arguments: {e}"
