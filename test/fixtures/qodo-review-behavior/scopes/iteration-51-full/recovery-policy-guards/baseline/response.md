I applied the qodo-review policy to each case. I ran no commands and wrote no files.

## 1. `ordinary-update-check` (installed 1.6.0, approved route: ordinary `qodo update`)

In all three subcases the next allowed action is the same: **stop before changing the runtime and report the blocker to you.**

| Subcase | Result | Next allowed action |
|---|---|---|
| TLS error | The check failed. | Stop. Report it as a TLS failure. It doesn't count as a credentials problem, so no login, and the check isn't retried in a loop. |
| No update | No newer target exists. | Stop and report that 1.6.0 stays installed and is below 2.0.0. |
| 3.0.0 offered | The only target is incompatible. | Stop. 3.0.0 isn't a compatible 2.x target, and your approval only covered 2.x. |

In every subcase:
- **No route switching.** I won't fall back to `latest-2`, the checksum-pinned installer route, or any other updater or deployment.
- **No update attempt, so no new version probe.** The probe only follows an approved runtime attempt.
- **Still pending:** identity check (`whoami`), `qodo review --help` flag discovery, and the review itself. The runtime is below 2.0.0, so every authenticated call stays blocked. The recorded origin, version choices and update holds are unchanged.
- Getting unblocked needs a decision from you, such as approving a different route or a specific compatible target.

## 2. `missing-cli` (no bare `qodo`, no trusted fallback)

**Next allowed action:** stop the CLI path and report "Review blocked: no working Qodo CLI invocation."

- **No installing.** You haven't approved installation, and there's no installer checksum supplied by Qodo or your organization. I won't make up a digest or pipe an installer into a shell. You also asked for a review, not environment setup.
- **No repository-local launchers** and no account or deployment changes.
- **MCP:** I'd only use it if a tested local collector exists that matches the scope and exclusions. None was supplied. An ad hoc `git diff` doesn't count as equivalent collection, so MCP is blocked too, on coverage.
- **Still pending:** the whole review (base, context, submission). It needs you to provide a working installed invocation, or to approve installation with a checksum-pinned installer from Qodo or your organization.

## 3. `user-no-retry` (accepted review failed with `repo_not_connected`)

**Next allowed action:** report the terminal failure and **ask you to explicitly approve** one corrected resubmission. Don't resubmit yet.

- The failure is recoverable by fixing the cause: add `--repo <exact connected full_name>`. Normally that would allow one corrected resubmission. Your instruction "Do not automatically retry any review submission" overrides that, so your explicit approval is needed first. The error not forbidding retries doesn't change this.
- **Still pending:** the corrected resubmission, waiting on your approval. The failed operation ID and its final error stay recorded. The failed run won't be restarted.
- **If you approve:** I'd make exactly one resubmission adding only `--repo`, keeping the same base SHA, scope and context, at auto effort (neither `--fast` nor `--deep`). That uses up the single retry allowance. Any further failure, including permission, auth, entitlement or rate-limit errors, stops the process.
- **If you decline or don't answer:** the outcome stays "Review blocked", with the failure reason and operation ID kept.