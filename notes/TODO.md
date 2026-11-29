# TODO

## git push in the sandbox

The sandbox hides the Keychain, so push can't find my GitHub token. Unhiding it works, but then any command can read the token with `git credential fill`.

Options:
- Unhide the Keychain. Easy, but unsafe.
- Run push outside the sandbox, always with a y/n.
- Let the proxy add the token on the way out, so the sandbox never holds it. This is how production agents do it. Worth trying as a mini-project.

## Gaps

- The `*.pem` rule also hides `.venv/.../cacert.pem`. Python HTTPS might break inside the sandbox.
- Runs on macOS only. Linux would need bubblewrap or a container.

## Ideas

- A `--file` flag to choose what goes into the context.
