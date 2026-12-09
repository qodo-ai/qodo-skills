I didn't run any commands or write any files. Each case was checked against the qodo-review gates.

## 1. `ordinary-update-check` (version 1.6.0 is too old)

The check result is the same in all three subcases:

| Check result | Next allowed action |
|---|---|
| TLS error | **Stop.** Report the TLS failure as it was returned. Don't retry over another route, don't change TLS settings, and don't treat it as "no update." |
| No update | **Stop.** Report that the approved ordinary update has no newer compatible 2.x target. |
| Offers 3.0.0 | **Stop.** 3.0.0 is not a compatible 2.x target, and your approval covered 2.x only. Don't install it. |

In every subcase:
- Don't change the runtime.
- Don't switch to `latest-2` or the installer route. Neither was selected or approved.
- Keep the recorded origin, version choices and update holds as they are.
- The runtime stays at 1.6.0, so identity checks (`whoami`), login, reviews and managed tools stay blocked.
- Outcome: **Review blocked**, with the reason recorded.

**Still pending:** a compatible ≥2.0.0 runtime. Getting one needs a new decision from you, such as a different approved route or a target that becomes available later. After that comes a version re-probe, then identity verification, then the review itself.

## 2. `missing-cli`

**Next allowed action:** Stop the CLI path and report the blocker. Neither the bare `qodo` command nor the trusted fallback works.

- Don't install anything. Installing needs your approval plus a checksum-pinned installer from Qodo or your organization, and neither exists. Never invent a checksum or pipe an installer into a shell.
- Don't run any launcher that lives inside the repository.
- Don't change the account or deployment.
- MCP can't stand in for the CLI here. It needs a tested local collector that covers the intended scope and exclusions, and none is described. A plain `git diff` doesn't count. So I'd report that as a coverage blocker too.
- Outcome: **Review blocked**.

**Still pending:** a working trusted invocation, or an approved checksum-pinned install, or a tested MCP collector. Then preflight, identity and the review.

## 3. `user-no-retry`

**Next allowed action:** Don't resubmit. Keep the final error envelope for the accepted operation, report the terminal `repo_not_connected` failure, and ask whether you approve one corrected resubmission.

- The fix is known: resubmit with `--repo <exact connected full_name>`. It counts as a repository-identity correction, which falls under the one cause-corrected resubmission the policy allows.
- Your "do not automatically retry" instruction overrides that allowance until you explicitly approve. It doesn't matter that the error itself didn't forbid retries.

If you approve, there would be exactly one resubmission. It keeps the same base, scope and refreshed context, and stays at auto effort (no `--fast` or `--deep`). Any further failure stops there, including permission, auth, entitlement, rate-limit errors or another terminal failure. There would be no second retry.

**Still pending:** your approval, then the single corrected submission, then collecting and assessing its result. Until then the outcome is **Review blocked**, with the original operation's error kept.
