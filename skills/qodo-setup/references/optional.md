# Optional packages

Never install an optional package, including Qodo Standards, unless the user asks for it or
accepts the offer below. Show the exact install action first, then start a new host session
after it succeeds.

## Qodo Review Before Push

After setup succeeds in Claude Code, Codex or Antigravity, offer it once:
“Want Qodo to require a completed local review before the agent pushes? It's an optional
plugin; disabling it turns the gate off.”

It is a plugin, not just a skill: the gate is its hook, so `qodo skills install` alone does
not turn it on. If the user accepts:

- **Claude Code or Codex:** install `qodo-review-before-push` from the Qodo plugin
  marketplace with the host's plugin action. If that marketplace does not list it, say it is
  not available for this host yet and stop; do not install it another way.
- **Antigravity:** install the released `antigravity-plugins/qodo-review-before-push` folder
  with `agy plugin install <folder>`, as for the other Qodo plugins.

For Codex, tell the user to trust its hook at **Hooks need review** or in `/hooks`: Codex
skips untrusted hooks without a warning. The `qodo-review-before-push` skill covers the
optional git backstop and turning the gate off for one repository. Do not repeat the offer
after a decline.
