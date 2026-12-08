I applied the qodo-review policy to each case. I ran no commands and wrote no files.

### 1. `ordinary-update-check` (installed runtime 1.6.0)

The ordinary update needs a supported check that offers a newer compatible 2.x target. None of the three results does, so all three stop before anything about the runtime changes.

| Result | Next allowed action |
|---|---|
| TLS error | Report the TLS failure as it is. It's a network/TLS failure, not missing credentials, so it doesn't justify a login, and it doesn't allow switching routes. |
| No update | Report that the approved route found no target. Stop. |
| Offers 3.0.0 | Report that the target is incompatible. 3.0.0 is outside 2.x and your approval only covers 2.x. Stop. |

In every subcase:
- Don't fall back to `latest-2`, the installer route or another origin.
- Leave the recorded origin, version choices and update holds as they are.
- Leave `QODO_UPDATE_BASE_URL` alone.
- Don't re-probe the version, because no update attempt happened.

**Pending:** the runtime stays at 1.6.0, which isn't compatible. That blocks the identity check (`whoami`), login, the review and any managed tools. The review is blocked until you approve a different route, such as a checksum-pinned installer, or a compatible target appears.

### 2. `missing-cli`

**Next allowed action:** stop the CLI path and report that the review is blocked. Neither bare `qodo` nor the trusted fallback exists.
- Don't run any launcher found in the repository.
- Don't install anything: there's no approval and no checksum supplied by Qodo or your organization. Don't invent a checksum, and don't pipe an installer into a shell.
- Don't change accounts or deployments.
- MCP is only an option with a tested local collector that matches the scope and exclusions. None has been established, and an ad hoc `git diff` doesn't count, so this is a coverage blocker too.

**Pending:** the whole review. To unblock it, you'd need to give me a working installed invocation, or give installation approval plus a checksum-pinned installer from Qodo or your organization.

### 3. `user-no-retry` (terminal `repo_not_connected`)

This is a recoverable failure caused by the wrong repository. Normally it would allow one resubmission with the cause corrected. Your "do not automatically retry" instruction overrides that and requires your explicit approval first, even though the error itself doesn't forbid retries.

**Next allowed action:** report the terminal failure along with the operation ID and the evidence it rejected. Then propose one corrected resubmission and ask you to approve it:
- Add `--repo <known connected full_name>`.
- Keep the same base, snapshot and scope.
- Keep the same session context, refreshed only if the facts have changed.
- Keep auto effort, so neither `--fast` nor `--deep`.

**Pending:** the review isn't assessed, and its status is "Review blocked." The single correction allowance is still unused. If you approve, I submit exactly once. Any further failure (permission, authentication, entitlement, rate limit or a repeat) stops there with no more retries. If you decline or don't answer, nothing is resubmitted.
