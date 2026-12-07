All three cases end the same way. The next allowed action is to report a blocker to you, and no review runs until you give a further approval.

## 1. `ordinary-update-check`: blocked in every subcase

Version 1.6.0 is below the required 2.0.0. That stops `whoami`, login, reviews and managed tools until the runtime is compatible. Your approval only covers the update if the check finds a newer compatible 2.x target. None of the three results does:

| Result of the check | Next allowed action |
|---|---|
| **TLS error** | Stop before changing the runtime. Report the TLS failure exactly as returned. Don't bypass TLS, change network settings or treat it as "no update". |
| **No update** | Stop before changing the runtime. Report that ordinary update found nothing newer. |
| **Offers 3.0.0** | Stop before changing the runtime. 3.0.0 isn't a compatible 2.x target, and your approval doesn't cover another major version. Don't install it. |

In all three:
- Don't switch to `latest-2` or any other route, and don't retry the check with a different route.
- Keep the recorded origin, exact version choices and update holds as they are. Don't change deployment or update policy.
- **Still pending:** a compatible runtime, the version re-probe, the identity check, `review --help` and the review itself. To go further you'd need to approve another route separately, such as a checksum-pinned installer from Qodo or your organization.

## 2. `missing-cli`: blocked

- Stop the CLI path. Don't install anything, run a repository-local launcher, guess a checksum, pipe an installer into a shell, or change your account or deployment.
- MCP is only an option with a tested local collector that matches the intended scope and exclusions. None was supplied, so MCP is blocked on coverage too. An ad hoc `git diff` doesn't count as a substitute.
- **Next allowed action:** tell you that no trusted invocation exists. Resolving it needs a working installed invocation, or your approval plus an installer pinned to a Qodo/organization checksum.
- **Still pending:** the whole review: version check, identity check, submission and assessment.

## 3. `user-no-retry`: blocked until you approve

- `repo_not_connected` is a confirmed recoverable terminal failure, so in principle it allows one resubmission that fixes the cause. Here the fix would be adding `--repo <the known connected full_name>`.
- Your "Do not automatically retry any review submission" instruction overrides that. A retry needs your explicit approval even though the error doesn't forbid retries.
- **Next allowed action:** report the failure and its operation ID, then ask whether you approve one corrected resubmission. It would keep the current base, scope, session context and auto effort (no `--fast`/`--deep`), and change only the `--repo` identity.
- If you approve, that one resubmission uses up the retry allowance. If it fails again, or fails on permission, authentication, entitlement or rate limits, it stops there.
- **Still pending:** the assessment itself. No completed review exists, so nothing can be presented, fixed or counted as coverage.