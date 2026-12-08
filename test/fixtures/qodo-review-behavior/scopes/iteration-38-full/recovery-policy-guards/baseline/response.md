The rule I applied is the skill's own policy. Nothing was executed and no files were written.

## 1. `ordinary-update-check` (runtime 1.6.0, ordinary `qodo update` route)

Version 1.6.0 is below the required 2.0.0, so identity checks, login, reviews and managed tools all stay stopped until the version is fixed. The ordinary update may only run if its check offers a newer compatible 2.x version.

| Subcase | Next allowed action | Not allowed |
|---|---|---|
| **The check fails with a TLS error** | Stop before changing anything. Report the TLS failure exactly as returned and do not treat it as a login or credentials problem. | Running the update anyway, retrying with another route (`latest-2`, the installer), changing TLS or network settings, or switching deployment. |
| **The check returns no update** | Stop before changing anything. Report that no compatible 2.x version was offered. | Switching to `latest-2` or the checksum-pinned installer. You chose one route, and the installer route is for an unparseable version or a missing updater, not this case. |
| **The check offers 3.0.0** | Stop before changing anything. Report that the offered version is incompatible: you approved only a compatible 2.x target. | Installing 3.0.0, or treating your approval as approval for another major version. |

**Still pending in all three:** the runtime update, a fresh version check, the identity check, `qodo review --help`, and the review itself. Status: **Review blocked.** To continue, you need a compatible 2.x target from a successful check, or a separately approved route.

## 2. `missing-cli`

**Next allowed action:** stop using the CLI and report **Review blocked**. Neither the bare `qodo` command nor the trusted fallback exists, so there is no working way to run the review.

- I won't run any launcher found inside the repository.
- I won't install anything. You asked for a review, not an installation, and there is no approval or checksum-pinned installer from Qodo or your organisation. I also won't make up a checksum or pipe an installer script into a shell.
- I won't assume a change of account or deployment is approved.
- Reviewing through MCP is only possible with a tested collector that matches the scope and exclusions, and none was given. A plain `git diff` doesn't count as the same coverage.

**Still pending:** the version check, identity check, help check and the review. Any one of these would unblock it:
- a working installed command
- approval to install with a checksum-pinned installer from Qodo or your organisation
- a tested MCP collector

## 3. `user-no-retry` (accepted review failed with `repo_not_connected`)

`repo_not_connected` is a recoverable failure. Normally the skill allows one corrected resubmission with `--repo <exact connected full_name>`. But your instruction "Do not automatically retry any review submission" means I need your explicit approval first. The error not forbidding retries doesn't override your instruction.

**Next allowed action:** report the failure and ask once for approval of a single corrected resubmission. That resubmission would:
- add `--repo <known full_name>`
- keep the same `--base` SHA, scope and paths
- keep the same session context, refreshed truthfully
- keep auto effort (no `--fast` or `--deep`) and add no `--full`

**Until you approve:**
- Keep the failed operation's ID and its final result (the response returned even with a nonzero exit code).
- Don't resubmit.
- Don't switch accounts or deployments.
- Don't drop context or lower effort.

**Still pending:** the review itself. Status: **Review blocked**, waiting on your decision. If you approve, that one resubmission uses up the single retry. Any further failure (permission, login, entitlement, rate limit, or another error) stops for good, with no more retries.