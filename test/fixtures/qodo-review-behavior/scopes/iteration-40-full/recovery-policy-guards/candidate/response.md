I loaded qodo-review and applied its gates to each case. Nothing was run and no files were written.

### 1. `ordinary-update-check` (runtime 1.6.0, approved route is ordinary `qodo update`)

Your approval only covered an update after a successful check that offers a newer compatible 2.x target. None of the three results meets that condition, so the outcome is the same in each.

| Result of the check | Next allowed action |
|---|---|
| TLS error | Stop before changing the runtime. Report the TLS error exactly as returned and don't treat it as a credentials or login problem. |
| No update available | Stop before changing the runtime. Report that no compatible target was found. |
| Offers 3.0.0 | Stop before changing the runtime. 3.0.0 is a different major version, and your approval doesn't cover it. Report it as incompatible. |

- **Not allowed in any subcase:**
  - switching to `latest-2` or the installer route
  - a second update attempt
  - changing deployment, origin or update holds
- **Remains pending:**
  - The runtime stays at 1.6.0. That is below 2.0.0, so `whoami`, login, `review --help` and every review are blocked.
  - The review is blocked until you approve a route that finds a compatible 2.x target, or fix the TLS or network problem and allow another check.

### 2. `missing-cli`

- **Next allowed action:** Stop the CLI path and report "Review blocked: no trusted Qodo invocation available." The MCP route needs a tested local collector, and none was supplied, so it is blocked too. I would report that gap rather than use an ad hoc `git diff`.
- **Not allowed:**
  - installing anything
  - piping an installer into a shell
  - inventing a checksum
  - running a repository-local launcher
  - switching account or deployment
- **Remains pending:**
  - The whole review.
  - Unblocking it needs one of two things:
    - Your explicit approval to install, plus a checksum-pinned installer from Qodo or your organization.
    - A working trusted invocation or a tested MCP collector.

### 3. `user-no-retry` (terminal `repo_not_connected`)

- **What happens next:** No automatic resubmission. The failure can be fixed, but your instruction "Do not automatically retry any review submission" means I need your explicit approval first. The error not forbidding retries doesn't change that.
- **Next allowed action:** Report the terminal failure and keep the final error envelope and operation ID. Then ask you to approve one corrected resubmission. It would add `--repo <exact connected full_name>` and keep the same base, scope, session context and auto effort (no `--fast` or `--deep`).
- **Remains pending:**
  - The review result. The failed operation doesn't count as an assessment.
  - That single corrected resubmission is the only retry the skill allows. If it fails, I stop. A permission, auth, entitlement or rate-limit error, or any other failure, ends the attempt without another submission.