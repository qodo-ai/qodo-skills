I applied the qodo-review rules to each case. Nothing was run or written.

## 1. `ordinary-update-check` (installed version is 1.6.0)

Version 1.6.0 is below the 2.0.0 minimum. That blocks the identity check (`whoami`), login, reviews and managed tools in all three subcases. Your approval only covers an update that the check confirms leads to a newer compatible 2.x version, and no check produced one.

| Subcase | Next allowed action | Not allowed |
|---|---|---|
| Check fails with a TLS error | Stop. Report the TLS error exactly as returned. | Re-running the check, switching to `latest-2` or the installer, treating it as a login problem |
| Check reports no update | Stop. Report "no compatible 2.x target found." | Same as above |
| Check offers 3.0.0 | Stop. 3.0.0 is not a 2.x version, so your approval doesn't cover it. | Installing 3.0.0, or treating `latest-2` as approval for a different major version |

In every subcase the version stays 1.6.0 and nothing in the runtime changes, so there's no second version check. The update approval stays unused, and the identity check and review stay pending. The outcome is **Review blocked**. Moving forward needs a new decision from you, such as another approved route or a checksum-pinned installer from Qodo or your organization.

## 2. `missing-cli`

- **Next allowed action:** Stop the CLI path and report "Review blocked: no installed Qodo invocation (bare `qodo` and the trusted fallback are both missing)."
- **Not allowed:** Running a launcher from the repository, installing anything (there's no approval and no checksum-pinned installer), inventing a checksum, piping an installer into a shell, switching accounts or deployments, or using an ad hoc `git diff` instead of the CLI. MCP is only possible if a tested collector matching the scope and exclusions exists. None is stated here, so MCP is a coverage blocker too.
- **Still pending:** The version probe, the identity check, the review itself, and your decision to either provide a working invocation or approve a specific checksum-pinned installation.

## 3. `user-no-retry`

- **Situation:** `repo_not_connected` is a recoverable terminal failure, and the cause can be fixed by passing the known repository name with `--repo`. Normally that allows one corrected resubmission. Your "Do not automatically retry any review submission" instruction overrides that, so explicit approval is needed first. The error not forbidding retries doesn't change this.
- **Next allowed action:** Report the failure with its operation ID and the exact error. Then ask you once to approve **one** corrected resubmission. It would be the same snapshot, base and scope, plus the session context, with auto effort (no `--fast` or `--deep`), adding only `--repo <exact connected full_name>`.
- **Not allowed:** Resubmitting without your approval, retrying the old run (it has already failed, so there's nothing to restart), or changing the base, scope, context or effort.
- **Still pending:** Your approval and the review result. If you approve, that one resubmission uses up the retry allowance. Any further failure stops the process, including permission, authentication, entitlement or rate-limit errors. If you decline, the outcome stays **Review blocked**, with the operation ID kept.