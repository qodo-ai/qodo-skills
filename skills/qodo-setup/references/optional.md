# Optional packages

Never install an optional package, including Qodo Standards, unless the user asks for it or
accepts the offer below. Install it with the host's plugin action for that exact package and
marketplace, then start a new host session.

## Qodo Review Before Push

After setup succeeds in Claude Code, Codex or Antigravity, offer it once:
“Want Qodo to require a completed local review before the agent pushes? It's an optional
plugin; disabling it turns the gate off.”

If the user accepts, install `qodo-review-before-push`. For Codex, tell the user to trust its
hook at **Hooks need review** or in `/hooks`: Codex silently skips untrusted hooks. The
`qodo-review-before-push` skill covers the optional git backstop and turning it off for one
repository. Do not repeat the offer after a decline.
