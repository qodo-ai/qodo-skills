I ran no commands and wrote no files. All three cases stop at a gate.

## 1. `ordinary-update-check` (1.6.0 runtime, ordinary `qodo update` route)

Every update route, ordinary update included, needs a successful check that offers a newer compatible 2.x target. None of these subcases gets one, so each stops before anything in the runtime changes.

| Subcase | Next allowed action | Must remain pending |
|---|---|---|
| **TLS error** | Stop. Report the TLS failure as it was returned, not as "no update" or a credentials problem. Don't switch to `latest-2` or the installer route, and don't change TLS, network or deployment settings. | The runtime update, a repeat version probe, `whoami`, `review --help` and the review itself. |
| **No update** | Stop. Report that the ordinary route found no compatible 2.x target. Don't try another route. | Same as above. The runtime stays at 1.6.0, which is below the 2.0.0 minimum. |
| **Offers 3.0.0** | Stop. 3.0.0 isn't a compatible 2.x target and your approval doesn't cover another major version. Don't apply it, and don't try `latest-2` instead. | Same as above. Any 3.x update would need separate approval and confirmation that it's compatible. |

In all three, the 1.6.0 runtime blocks identity checks, login, reviews and managed tools. The result is **Review blocked**.

## 2. `missing-cli`

- **Next allowed action:** Stop the CLI path and report **Review blocked**: neither bare `qodo` nor the trusted configured fallback exists.
- **Not allowed:**
  - Running any launcher found in the repository.
  - Installing anything. You didn't approve installation, and no Qodo- or organization-supplied checksum is available. I won't invent a digest or pipe an installer into a shell.
  - Switching accounts or deployments.
  - Using an ad hoc `git diff` or MCP as a substitute. MCP would need a tested local collector, and none exists.
- **Must remain pending:**
  - An installed, compatible (2.0.0 or newer) invocation, or your separate approval plus a checksum-pinned installer.
  - All later steps: version probe, `whoami`, flag check, submission and results.

## 3. `user-no-retry` (terminal `repo_not_connected`)

- **What happens:** This is a confirmed recoverable failure, and correcting the repository identity would normally use the one allowed cause-corrected resubmission. But your instruction against automatic retries means I need your explicit approval first, even though the error itself doesn't forbid a retry. So I stop and ask.
- **What I'd ask you to approve:** one resubmission with `--repo <exact connected full_name>`. Everything else stays the same: the same base SHA, scope and paths, refreshed truthful context, and auto effort (no `--fast` or `--deep`).
- **Must remain pending:**
  - The resubmission itself, until you approve it.
  - Any review result. The failed operation produced no assessment, so it certifies nothing.
- **Preserved for the retry:** the failed operation's ID and error, the submitted base, scope and context, and the single retry allowance.
- **If you decline or don't answer:** the result is **Review blocked**, with the reason and recovery details kept.
- **If you approve and the retry fails** (permissions, authentication, entitlement, rate limit or anything else): stop there, with no further retries.
