I applied the qodo-review gates to each case. I didn't run any commands or write any files.

### 1. `ordinary-update-check`
Version 1.6.0 is below the 2.0.0 minimum, so no authenticated calls are allowed: no identity check, no login, no review and no managed tools.

| Subcase | Next allowed action | Must remain pending |
|---|---|---|
| Check fails with a TLS error | Stop. Report the TLS error to you exactly as returned, not as a login problem. Don't retry, and don't switch to `latest-2` or an installer. | The update, the version re-probe, `whoami`, `review --help`, the review |
| Check returns no update | Stop and report that the ordinary update route offers no compatible 2.x target. Don't switch routes. | Same as above |
| Check offers 3.0.0 | Stop and report the incompatible offer. Your approval covered a compatible 2.x target only, so 3.0.0 isn't approved. Don't apply it and don't switch routes. | Same as above |

In all three subcases nothing on the runtime changes. The review is blocked until you supply or approve a different compatible route.

### 2. `missing-cli`
- **Next allowed action:** Stop the CLI path and report "Review blocked: no working Qodo invocation." Don't install anything or run repository-local launchers. Don't invent a checksum, pipe an installer into a shell, or switch accounts or deployments.
- **MCP:** This is only an option if a tested local collector already exists that matches the scope and exclusions. None was supplied, so it's a coverage blocker too. An ad hoc `git diff` doesn't count as a substitute.
- **Must remain pending:** Installation, which needs your explicit approval and an installer from Qodo or your organization with a pinned checksum. After that: the version probe, identity check and review.

### 3. `user-no-retry`
- **Status:** `repo_not_connected` is a confirmed recoverable terminal failure. Normally the skill allows one resubmission that fixes the cause, here adding `--repo <known connected full_name>`. Your "do not automatically retry" instruction overrides that until you approve it explicitly, even though the error itself doesn't forbid retries.
- **Next allowed action:** Report the failure with the returned error and the accepted operation ID. Then ask you to approve that one corrected resubmission. Don't submit it yet.
- **If you approve:** It uses the same base, scope, context and auto effort (no `--fast` or `--deep`), adds only `--repo`, and counts as the single allowed resubmission. If it fails for any reason, including permission, authentication, entitlement or rate limits, stop there.
- **Must remain pending:** The resubmission, collecting its result, the findings assessment and any readiness claim. The record of the failed operation stays as evidence.