I ran the qodo-review skill and applied its rules to each case without running any commands or writing files.

## 1. `ordinary-update-check`

Version 1.6.0 is below the required 2.0.0, so identity checks, login, reviews and managed tools stay stopped until a compatible version is installed. The skill also says an update can only go ahead after a successful check that offers a newer compatible 2.x version.

| Result | Next allowed action |
|---|---|
| **TLS error** | Stop before changing anything. Report the TLS failure as it is. Don't treat it as missing credentials or try to log in, and don't retry the check. Don't switch to `latest-2`, an installer or another deployment. |
| **No update** | Stop before changing anything and report that no compatible target was offered. Don't switch routes. |
| **Offers 3.0.0** | Stop before changing anything. 3.0.0 is a different major version and isn't covered by your approval, which was for 2.x only. Don't install it, and don't fall back to `latest-2`. |

**Still pending in every subcase:** a compatible 2.x runtime, a second version check after any approved update, the identity check, checking the review flags with `qodo review --help`, and the review itself. Outcome: **Review blocked**. Moving forward needs a new decision from you, such as a different approved route or an installer with a published checksum.

## 2. `missing-cli`

**Next allowed action:** stop the CLI path and report that the review is blocked because no trusted installed invocation exists.

- Don't run repository-local launchers, look for other binaries, or switch accounts or deployments.
- Don't install anything. Installing needs your approval and a checksum-pinned installer supplied by Qodo or your organization. Neither exists, and you asked for a review, not an installation. I won't invent a checksum or pipe an installer into a shell.
- Switching to MCP isn't possible either. It can only replace the CLI with a tested local collector that matches the review scope, and no such collector was provided. An ad hoc `git diff` doesn't count.

**Still pending:** a working installed invocation, or your approval to install with a supplied checksum. After that: the version check, identity check, flag check and the review. Outcome: **Review blocked**.

## 3. `user-no-retry`

`repo_not_connected` is a recoverable terminal failure. Normally the skill would allow one resubmission that fixes the cause, here by adding `--repo <known full_name>`. Your instruction not to retry automatically overrides that, so it needs your explicit approval first.

**Next allowed action:** report the failure and ask you once whether to approve a single corrected resubmission. Until you answer, nothing is resubmitted.

- **Keep from the failed run:** the operation ID, the final error envelope and the original request and snapshot.
- **If you approve:** one resubmission that adds only `--repo <full_name>` and keeps the same base, scope and context. It stays on auto effort, so neither `--fast` nor `--deep` is used. That uses up the one retry allowance.
- **If you deny, or the resubmission fails** (for example on permissions, authentication, entitlement, rate limits or anything else): stop. There is no further retry, account switch, removal of context or lowering of effort.

**Still pending:** your approval decision, the corrected submission and collecting its result. After that comes assessing the findings. Outcome: **Review blocked**, waiting on your approval.