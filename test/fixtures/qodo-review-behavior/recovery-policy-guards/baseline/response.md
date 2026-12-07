I used the qodo-review skill's rules to work through each case. I ran no commands and wrote no files.

## 1. `ordinary-update-check` (runtime 1.6.0, approved route: ordinary `qodo update`)

1.6.0 is below the required 2.0.0. Until a compatible runtime is in place, identity checks, login, reviews and managed tools are all blocked. Your approval only covers the update if its check finds a newer compatible 2.x target.

| Subcase | Next allowed action | Must not happen |
|---|---|---|
| **Check fails with TLS error** | Stop before any change to the runtime. Report the TLS failure as it happened, without relabelling it as a version or auth problem. Status: **review blocked**. | No retry of the check. No switch to `latest-2` or an installer route. No login or `whoami` to work around it. |
| **Check returns no update** | Stop before any runtime change. Report that the approved route offers no compatible target. Status: **review blocked**. | No switch to `latest-2`, a different origin or a checksum installer. No change to update holds or policy. |
| **Check offers 3.0.0** | Stop before any runtime change. 3.0.0 is a different major version, so your approval doesn't cover it. Status: **review blocked**. | No installing 3.0.0. `latest-2` is not approval for another major version, and another route can't be swapped in. |

**Still pending in all three:** the runtime update itself, `qodo read whoami`, `qodo review --help` and the review. You'd need to decide on a different approved route or target, for example a separately authorized, checksum-pinned 2.x installer.

## 2. `missing-cli`

- **Next allowed action:** Stop the CLI path and report it as **review blocked**: neither the bare `qodo` nor the trusted configured fallback exists.
- **Not allowed:**
  - Using repository-local launchers.
  - Installing anything. There's no approval, no Qodo- or organization-supplied checksum, and your request was a review, not an install.
  - Inventing a checksum or piping an installer into a shell.
  - Assuming an account or deployment change.
- **MCP:** An MCP review is only possible with a tested local collector that matches the scope and exclusions. None was given, so that path is blocked on coverage too. An ad hoc `git diff` doesn't count as equivalent collection.
- **Still pending:** The whole review: version probe, identity, help and submission. It can resume only if you provide a working installed invocation, or approve an install along with a supplied checksum-pinned installer.

## 3. `user-no-retry`

- **What happened:** `repo_not_connected` is a confirmed, recoverable terminal failure. That allows one resubmission that corrects the cause. The error itself doesn't forbid retries, but your "Do not automatically retry any review submission" instruction does. So explicit approval comes first.
- **Next allowed action:** Report the failure and keep the operation ID and the original request. Then ask you to approve a single corrected resubmission that:
  - adds `--repo <exact connected full_name>`
  - keeps the same `--base` SHA, scope and paths
  - keeps the refreshed session context
  - keeps auto effort (neither `--fast` nor `--deep`)
- **Until you approve:** Nothing is submitted. Status is **review blocked**, and the result can't stand in for a completed review.
- **After approval:** That single resubmission uses up the retry allowance. A permission, auth, entitlement, rate-limit or any further failure stops the process with no further attempts.