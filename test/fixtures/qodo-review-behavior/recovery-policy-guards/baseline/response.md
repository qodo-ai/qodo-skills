I applied the qodo-review policy to each case. Nothing was run and no files were written.

## 1. `ordinary-update-check` (runtime 1.6.0)

Version 1.6.0 is older than the required 2.0.0. That blocks identity checks, login, reviews and managed tools until a compatible runtime is confirmed. The ordinary `qodo update` route can only proceed if its check offers a newer compatible 2.x target. None of the three results does that.

| Check result | Next allowed action | Not allowed |
|---|---|---|
| TLS error | Stop. Report the TLS failure to you exactly as returned. | Changing the runtime, retrying the check under another route, or treating it as an auth problem and logging in. |
| No update | Stop. Report that no compatible target is offered. | Changing the runtime or switching to another route. |
| Offers 3.0.0 | Stop. Report that the target is incompatible. Your approval covers 2.x only, not another major version. | Installing 3.0.0. |

In all three subcases:
- **Still pending:** the runtime upgrade, the version re-probe, the identity check (`whoami`) and the review itself.
- **Kept as is:** the recorded origin, exact version choices and any update holds.
- **Not used:** `latest-2`, an installer, or another deployment. Switching routes after a failed check is not allowed.
- **Outcome:** review blocked.

## 2. `missing-cli`

The CLI path stops. Neither bare `qodo` nor the trusted configured fallback works.

- **Not allowed:** installing anything, inventing a checksum, piping an installer into a shell, running a launcher from the repository, or changing accounts or deployments. Your request covers a review, not installing tools.
- **MCP:** this is only an option with a tested local collector that matches the intended scope. None is described here, and an ad hoc `git diff` doesn't count as one.
- **Next allowed action:** report the blocker. Installation would need your approval plus a checksum-pinned installer supplied by Qodo or your organization.
- **Still pending:** the entire review. Outcome: review blocked.

## 3. `user-no-retry`

`repo_not_connected` is a recoverable terminal failure. Normally it would allow exactly one resubmission with the cause fixed, here by adding `--repo <exact connected full_name>`. Your "Do not automatically retry any review submission" instruction overrides that, so the resubmission needs your explicit approval first.

- **Next allowed action:** report the terminal failure, keep the operation ID and final result, and ask whether to approve one resubmission with `--repo` set to the exact connected repository name.
- **If you approve:** I'd make one submission that keeps the same base, scope and context. Effort stays on auto, meaning neither `--fast` nor `--deep`. That submission uses up the single retry allowance. Any further failure, or a permission, authentication, entitlement or rate-limit error, stops the process.
- **If you don't approve:** nothing else is submitted.
- **Still pending:** the corrected resubmission and the entire assessment. The failed run certifies nothing. Outcome: review blocked until you decide.
