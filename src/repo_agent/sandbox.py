"""Sandbox for shell commands: the OS enforces the walls, not our Python checks.

Two parts:
  1. A macOS Seatbelt profile (sandbox-exec): limits FILES and blocks ALL network,
     except one door: our local proxy port.
  2. A tiny HTTPS proxy behind that door: it lets through only allowlisted DOMAINS.

    command ──X──► internet                (blocked by the OS)
    command ──► 127.0.0.1:PORT (proxy) ──► github.com   (allowed domain)
                                      ──X  evil.com     (refused by proxy)
"""
import os
import re
import select
import socket
import subprocess
import threading

ALLOWED_DOMAINS = ["github.com", "githubusercontent.com"]  # a domain and all its subdomains


def domain_allowed(host: str) -> bool:
    host = host.lower().rstrip(".")
    return any(host == d or host.endswith("." + d) for d in ALLOWED_DOMAINS)


# ---------- part 2: the domain-filtering proxy ----------

def _pipe(a: socket.socket, b: socket.socket) -> None:
    """Copy bytes both ways until one side closes, like two io.Copy goroutines in Go."""
    sockets = [a, b]
    while True:
        readable, _, _ = select.select(sockets, [], [], 60)
        if not readable:
            return  # idle for 60s
        for s in readable:
            data = s.recv(65536)
            if not data:
                return
            (b if s is a else a).sendall(data)


def _handle(client: socket.socket) -> None:
    """Handle one connection. HTTPS clients (git, curl) send: CONNECT host:443 HTTP/1.1"""
    try:
        request = client.recv(65536).decode("latin-1")
        first_line = request.split("\r\n")[0]          # e.g. "CONNECT github.com:443 HTTP/1.1"
        method, target, _ = first_line.split(" ", 2)
        host, _, port = target.partition(":")

        if method != "CONNECT" or not domain_allowed(host):
            print(f"  [proxy] BLOCKED  {method} {target}")
            client.sendall(b"HTTP/1.1 403 Forbidden\r\n\r\n")
            return

        print(f"  [proxy] allowed  {target}")
        upstream = socket.create_connection((host, int(port or 443)), timeout=30)
        client.sendall(b"HTTP/1.1 200 Connection Established\r\n\r\n")
        _pipe(client, upstream)  # from here on it's encrypted TLS: we just pass bytes through
        upstream.close()
    except Exception as e:
        print(f"  [proxy] error: {e}")
    finally:
        client.close()


def start_proxy() -> int:
    """Start the proxy on a random free port in a background thread. Returns the port."""
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.bind(("127.0.0.1", 0))  # port 0 = "OS, pick any free port"
    server.listen()

    def serve():
        while True:
            client, _ = server.accept()
            threading.Thread(target=_handle, args=(client,), daemon=True).start()  # like `go handle(conn)`

    threading.Thread(target=serve, daemon=True).start()
    return server.getsockname()[1]


# ---------- part 1: the Seatbelt (sandbox-exec) profile ----------

def make_profile(root: str, port: int) -> str:
    """Seatbelt rules. Later rules override earlier ones, so: allow all, then cut away."""
    home = os.path.expanduser("~")
    return f"""
(version 1)
(allow default)

; NETWORK: nothing, except our proxy's port on this machine
(deny network*)
(allow network-outbound (remote ip "localhost:{port}"))
(allow network* (remote unix-socket))

; FILES: hide the whole home folder...
(deny file-read* file-write* (subpath "{home}"))
; ...except the repo itself, plus git's own config (your name/email for commits)
(allow file-read* file-write* (subpath "{root}"))
(allow file-read* (literal "{home}/.gitconfig") (subpath "{home}/.config/git"))
(allow file-read-metadata (literal "{home}"))
; NOTE: ~/Library/Keychains stays hidden, so `git push` can't find credentials here.
; Allowing it would expose the GitHub token to every command. See docs/DESIGN.md (Limits).

; SECRETS: never readable, even inside the repo (scoped to the repo: system .pem files
; like /etc/ssl/cert.pem are trusted certificates that HTTPS needs!)
(deny file-read* (literal "{root}/.env") (regex #"^{re.escape(root)}/.*\\.(key|pem)$"))

; EVALS: the agent's answer sheet. Commands can't read it (no peeking) or change it (no cheating).
; The grader runs outside the sandbox, so it can still use these files.
(deny file-read* file-write* (subpath "{root}/evals"))
"""


_port: int | None = None


def run_sandboxed(command: str, root: str, timeout: int = 60) -> subprocess.CompletedProcess:
    """Run a shell command inside the sandbox, with network routed through the proxy."""
    global _port
    if _port is None:
        _port = start_proxy()  # started once, on first use
    proxy = f"http://127.0.0.1:{_port}"
    env = {**os.environ, "HTTPS_PROXY": proxy, "https_proxy": proxy, "HTTP_PROXY": proxy, "http_proxy": proxy}
    return subprocess.run(
        ["sandbox-exec", "-p", make_profile(root, _port), "/bin/sh", "-c", command],
        cwd=root, env=env, capture_output=True, text=True, timeout=timeout,
    )
