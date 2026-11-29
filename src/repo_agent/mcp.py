"""A tiny MCP client: plain JSON-RPC over a subprocess's stdin/stdout, no SDK.

    repo-agent ──stdin──►  MCP server (e.g. github-mcp-server)
               ◄─stdout──

Three messages matter: initialize (handshake), tools/list (what can you do?),
tools/call (do this). One JSON object per line.
"""
import json
import os
import subprocess


class MCPClient:
    def __init__(self, command: list[str], env: dict | None = None):
        # Like exec.Command in Go, with pipes for stdin/stdout.
        self.proc = subprocess.Popen(
            command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            text=True, env={**os.environ, **(env or {})},
        )
        self.next_id = 0
        self.request("initialize", {
            "protocolVersion": "2025-06-18",
            "capabilities": {},
            "clientInfo": {"name": "repo-agent", "version": "0.1"},
        })
        self.notify("notifications/initialized")

    def notify(self, method: str, params: dict | None = None) -> None:
        """A notification has no id, so the server sends no reply."""
        self._send({"jsonrpc": "2.0", "method": method, "params": params or {}})

    def request(self, method: str, params: dict) -> dict:
        self.next_id += 1
        self._send({"jsonrpc": "2.0", "id": self.next_id, "method": method, "params": params})
        while True:  # skip anything that isn't our reply (e.g. server log notifications)
            line = self.proc.stdout.readline()
            if not line:
                raise RuntimeError("MCP server closed the connection")
            msg = json.loads(line)
            if msg.get("id") == self.next_id:
                if "error" in msg:
                    raise RuntimeError(msg["error"].get("message"))
                return msg["result"]

    def _send(self, msg: dict) -> None:
        self.proc.stdin.write(json.dumps(msg) + "\n")
        self.proc.stdin.flush()

    def list_tools(self) -> list[dict]:
        """MCP tool schemas, converted to the format Ollama expects. They're nearly the same."""
        tools = self.request("tools/list", {})["tools"]
        return [{
            "type": "function",
            "function": {"name": t["name"], "description": t.get("description", ""), "parameters": t["inputSchema"]},
        } for t in tools]

    def call(self, name: str, args: dict) -> str:
        result = self.request("tools/call", {"name": name, "arguments": args})
        text = "\n".join(c.get("text", "") for c in result.get("content", []) if c.get("type") == "text")
        return ("error: " if result.get("isError") else "") + (text or "(no output)")


def connect_github() -> MCPClient | None:
    """GitHub's official MCP server: read-only, and only 3 issue tools (every tool schema costs context tokens).
    The token goes to the server process, never to the model or the sandbox."""
    try:
        token = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, check=True).stdout.strip()
        return MCPClient(
            ["github-mcp-server", "stdio", "--read-only", "--tools", "list_issues,issue_read,search_issues"],
            env={"GITHUB_PERSONAL_ACCESS_TOKEN": token},
        )
    except (OSError, subprocess.CalledProcessError, RuntimeError) as e:
        print(f"  [mcp] github server not available: {e}")
        return None
