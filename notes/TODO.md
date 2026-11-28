# To explore later

Things I found while building and parked to come back to.

## Sandbox: git push credentials (layer 3)

- **Problem:** `git push` fails inside the sandbox ("could not read Username"), because the GitHub token is in the macOS Keychain (`~/Library/Keychains`) and the sandbox hides it.
- **Tried:** allowing the Keychain in the Seatbelt profile. Push then works, BUT `git credential fill` inside the sandbox prints the token. Any command could read it, and could even send it out through github.com (an allowed domain), for example in a gist.
- **Lesson:** whatever can *use* a secret can usually *read* it.
- **Options:**
  1. Allow the Keychain: easy, but the token is exposed to every command.
  2. Hybrid: run everything in the sandbox, but run `git push` outside it with a mandatory y/n.
  3. Credential injection (the production approach): the token lives only in the proxy, which adds it to requests on the way out (HTTPS man-in-the-middle). This is how Anthropic Managed Agents "vaults" work.
- **Explore:** build option 3 as a mini-project.

## Known leaks

- ~~`grep -rn KEY .` is auto-allowed and can read `.env`.~~ **Fixed:** the sandbox is now wired into `run_command`, and the OS blocks the read (`.env: Operation not permitted`).
- The sandbox's `*.pem` rule also hides `.venv/.../certifi/cacert.pem`, which is a public CA bundle and not a secret. Python HTTPS run inside the sandbox may break. A fix would be to exclude `.venv`.
- The sandbox is macOS-only (`sandbox-exec`). Linux needs something else (bubblewrap, containers).

## Ideas

- A `--file` CLI flag so the user can choose what goes into the context.
