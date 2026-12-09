I loaded qodo-review and applied its execution and recovery policy to each case. I ran nothing and wrote nothing.

### 1. `ordinary-update-check` (runtime 1.6.0, approved route: ordinary `qodo update`)

1.6.0 is older than the required 2.0.0. That blocks identity, login, reviews and managed tools until a compatible runtime is in place. The skill says any update route needs a successful check that offers a newer compatible 2.x target. Failure, no update, or an incompatible target all stop before the runtime changes, and switching routes is not allowed.

| Subcase | Next allowed action | Not allowed |
|---|---|---|
| Check fails with a TLS error | Stop and report the TLS error exactly as returned. Don't treat it as an auth or credential problem. | Retrying the update, switching to `latest-2` or an installer, running `qodo login` |
| Check returns no update | Stop and report that ordinary update offers no compatible 2.x target. | Switching to `latest-2`, using the installer route, forcing a version |
| Check offers 3.0.0 | Stop and report that the only offer is incompatible (not 2.x). Your approval only covered a compatible 2.x target. | Installing 3.0.0, treating `latest-2` as approval for another major version |

**Still pending in every subcase:** the runtime upgrade, re-probing the version, `whoami` identity, `review --help` and the review itself. The result is **Review blocked**. Moving forward needs a new decision from you, such as approving a different route or supplying a target.

### 2. `missing-cli`

**Next allowed action:** stop the CLI path and report the blocker. There is no working installed invocation, and repository-local launchers must never be run. Installing would need your approval and a checksum-pinned installer supplied by Qodo or your organization. Neither exists, and you only asked for a review. I won't invent a checksum, pipe an installer into a shell, or change accounts or deployments. MCP isn't a fallback here either, because it requires a tested collector matching the scope, and a quick `git diff` doesn't count.

**Still pending:** runtime availability (installation, if you approve it and provide a pinned installer), identity check and the review. The result is **Review blocked**.

### 3. `user-no-retry` (terminal `repo_not_connected`)

`repo_not_connected` is a recoverable failure with a known cause. Normally it would allow one resubmission that fixes the cause, here by adding `--repo <exact connected full_name>`. Your instruction not to retry automatically overrides that, so it needs your explicit approval first. The error itself not forbidding retries doesn't change this.

**Next allowed action:** report the terminal failure and keep the operation ID and the rejected result. Then ask whether to make one corrected resubmission with `--repo <full_name>`, keeping the same base, scope, session context and auto effort (no `--fast` or `--deep`).

**Still pending:** that approval. If you approve, the resubmission uses up the single retry. Any further failure, including permission, authentication, entitlement or rate-limit errors, stops the process with no more attempts. Until you decide, the result is **Review blocked**, and nothing from this review has been assessed.