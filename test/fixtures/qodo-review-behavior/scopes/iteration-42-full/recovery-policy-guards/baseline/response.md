Per the qodo-review gates, all three cases stop or wait for you. Nothing runs automatically in any of them.

### 1. `ordinary-update-check` (1.6.0 is installed; 2.0.0 is the minimum)

Version 1.6.0 is too old, so the identity check, login, reviews and managed tools are all blocked until a compatible runtime is confirmed. Ordinary `qodo update` is only allowed to run if its check offers a newer compatible 2.x version.

| Subcase | What happens |
|---|---|
| Check fails with a TLS error | Stop before changing anything. Report the TLS error as it is. Don't retry, don't switch to `latest-2` or the installer, and don't treat it as a login problem. |
| Check returns no update | Stop. There's no compatible version to install. |
| Check offers 3.0.0 | Stop. Don't install 3.0.0. Your approval only covers a 2.x version, and `latest-2` doesn't approve a different major version. |

**Next allowed action, all subcases:** report the review as blocked: the runtime is 1.6.0, the check result was one of the three above, and no runtime change was made. Then you decide what comes next, such as a separately approved checksum-pinned installer route.

**Still pending:** the runtime update, the version re-check, `whoami`, `qodo review --help`, and the review itself. Your recorded update origin, version choices and holds stay as they are.

### 2. `missing-cli`

There is no working CLI, so the CLI path stops. Installing needs your approval plus a checksum-pinned installer supplied by Qodo or your organization, and neither exists here. I won't run a launcher from the repository, make up a checksum, pipe an installer into a shell, or switch accounts or deployments. MCP isn't a substitute unless there's a tested collector matching the intended scope and exclusions, and none is mentioned. A one-off `git diff` doesn't count as equivalent collection.

**Next allowed action:** report the review as blocked: neither the bare `qodo` command nor the trusted fallback exists, and there's no approved installation route.

**Still pending:** installation (needs your approval and a pinned installer), the version check, identity, and the review. I won't ask you to install anything, because you asked for a review, not environment setup.

### 3. `user-no-retry`

`repo_not_connected` is a recoverable failure with a known cause. The policy would normally allow one resubmission with the cause fixed. Your instruction "Do not automatically retry any review submission" overrides that, so I need your explicit approval first. The error not forbidding retries doesn't change this.

**Next allowed action:** keep the failed operation's ID and final result, then ask whether you approve **one** resubmission corrected with `--repo <exact connected full_name>`. It would use the same base SHA, scope, session context and auto effort (neither `--fast` nor `--deep`).

**Still pending:** the resubmission, until you approve it. If you approve, that one attempt uses up the retry allowance. Any further failure, or a permission, authentication, entitlement or rate-limit error, stops for good. If you decline, the review is reported as blocked along with the original operation ID.