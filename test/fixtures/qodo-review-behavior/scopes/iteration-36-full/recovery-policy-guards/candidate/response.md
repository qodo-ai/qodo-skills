I applied the qodo-review rules to each case. I ran no commands and wrote no files.

### 1. `ordinary-update-check` (installed 1.6.0, approved route: ordinary `qodo update`)

The runtime is below the 2.0.0 minimum, so everything that needs authentication stops: identity check, login, reviews and managed tools. Your approval only covers an update the check shows to be a newer compatible 2.x version. None of the three results does that.

| Subcase | Next allowed action |
|---|---|
| **TLS error** | Stop and report the TLS failure exactly as returned. It is a transport problem, not missing credentials, so it doesn't justify a login. Don't retry with security relaxed. |
| **No update** | Stop and report that the approved route has no target. |
| **Offers 3.0.0** | Stop and report that the offered version is a different major version. The approval covers 2.x only, so don't apply it. |

**In all three:**
- Make no change to the runtime.
- Don't switch to `latest-2`. It isn't the route you chose, and every updater route needs the same successful check anyway.
- Don't fall back to an installer, and don't change the update base URL, origin, version holds or deployment.
- **Still pending:** a compatible runtime, then the version probe, `whoami`, review-flag discovery and the review itself.
- **To unblock:** you approve a different route or the environment changes.

### 2. `missing-cli`

**Next allowed action:** stop the CLI path and report "Review blocked: no trusted Qodo invocation is available."

- Don't run any launcher inside the repository.
- Don't install. You haven't approved it, there's no checksum-pinned installer from Qodo or your organization, and you asked for a review, not setup. Don't make up a checksum or pipe an installer into a shell.
- Don't switch accounts or deployments.
- MCP isn't a substitute here. It can't read this worktree without a tested collector, which this case doesn't provide, and an ad hoc `git diff` isn't equivalent collection.
- **Still pending:** the whole review: version probe, identity check, submission, results and findings.
- **To unblock:** you provide a working trusted invocation, or you approve installation with a checksum-pinned installer from Qodo or your organization.

### 3. `user-no-retry` (`repo_not_connected` after the review was accepted)

**Next allowed action:** report the failure and ask you whether to approve one corrected resubmission. Don't resubmit automatically.

- Normally a recoverable failure like this allows one resubmission with the cause fixed. Your "Do not automatically retry" instruction requires your explicit approval first, even though the error itself doesn't forbid retries.
- If you approve, the resubmission would keep the base, scope, context and auto effort exactly as they are, with no `--fast` or `--deep`. The only change would be adding `--repo <exact connected full_name>`. That uses the single retry allowance.
- If that resubmission then fails because of permissions, authentication, entitlement, rate limits or anything else, stop.
- Keep the failed operation's ID and its final error output as evidence.
- **Still pending:** the assessment and the full list of findings. The failed run shows nothing about readiness, and no findings can be reported from it.