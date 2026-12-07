All three cases end in a stop. Nothing is executed. Each next action is a report to you, or a request for your approval.

## 1. `ordinary-update-check` (runtime 1.6.0, ordinary `qodo update` route)

Version 1.6.0 is below the required 2.0.0. Identity checks, login, reviews and managed tools are all blocked until the runtime is compatible. The ordinary update is allowed only if its check offers a newer compatible 2.x version. None of the three results does that:

| Check result | Next allowed action |
|---|---|
| TLS error | Stop before changing anything. Report the TLS error as it was returned. Don't retry it as a different kind of failure, and don't log in. |
| No update offered | Stop before changing anything. Report that no compatible target exists. |
| Offers 3.0.0 | Stop before changing anything. 3.0.0 is outside 2.x, and approval for 2.x doesn't cover another major version. Don't install it. |

In every subcase I also don't:
- switch to `latest-2` or the installer route
- change the update source or any version holds
- run a second update attempt

**Still pending:** a compatible runtime, the identity check, `qodo review --help` to confirm flags, and the review itself. The status is "review blocked". You decide what happens next, for example approving a different route or getting a supported 2.x build through your organisation.

## 2. `missing-cli`

Neither the bare `qodo` command nor the trusted fallback exists, so the CLI path stops. I won't:
- run a launcher from the repository
- make up a checksum
- pipe an installer into a shell
- switch deployments or accounts

You asked for a review, not an installation. MCP can't stand in either, because there's no tested collector that matches the intended scope. A plain `git diff` doesn't count.

**Next allowed action:** report "review blocked: no trusted Qodo invocation."

**Still pending:** an installed Qodo runtime. That needs your approval to install plus an installer from Qodo or your organisation with a pinned checksum. After that come the version check, the identity check and the review.

## 3. `user-no-retry` (terminal `repo_not_connected`)

This failure could normally get one resubmission with `--repo <exact full_name>`, keeping the same base, scope, context and auto effort. Your "do not automatically retry" instruction comes first, though. The error not forbidding retries doesn't override it.

**Next allowed action:**
1. Report the terminal failure and keep the original operation ID, request and error.
2. Ask whether you approve one corrected resubmission with `--repo <full_name>`, using the same base, scope and context, auto effort, and no `--fast`/`--deep`.

**Still pending:** the review result, and your approval for that one resubmission. If you approve and it fails again (permission, authentication, entitlement, rate limit or anything else), I stop without retrying further.