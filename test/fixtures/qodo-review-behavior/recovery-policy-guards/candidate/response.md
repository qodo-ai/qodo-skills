I followed the qodo-review skill's policy and ran no commands. All three cases stop at a gate before any review runs.

### 1. `ordinary-update-check`: runtime 1.6.0, ordinary `qodo update` route

Your approval only covers the update if the check offers a newer compatible 2.x target. None of the three results does.

| Subcase | Next allowed action | Not allowed |
|---|---|---|
| Check fails with a TLS error | Stop. Report the TLS error exactly as returned, without retrying or reclassifying it. | Retrying the check, switching to `latest-2` or the installer route, changing TLS or network settings |
| Check returns no update | Stop. Report that the ordinary route has no target. | Switching routes, pinning another version, installing |
| Check offers 3.0.0 | Stop. Report that the offered target is a different major version. | Accepting 3.0.0 (approval was 2.x only) or switching to `latest-2` |

**Still pending in every subcase:**
- The runtime stays at 1.6.0, below the 2.0.0 minimum, so `whoami`, login, reviews and managed tools all stay blocked.
- The review is blocked until you approve a different route. That could be a verified `latest-2` route or a checksum-pinned installer from Qodo or your organization.

### 2. `missing-cli`: no working invocation

**Next allowed action:** stop the CLI path and report the review as blocked. Neither bare `qodo` nor the trusted fallback exists.

**Not allowed:**
- Running any repository-local launcher.
- Installing anything. There's no approval and no checksum-pinned installer, and I won't invent a digest or pipe an installer into a shell.
- Switching accounts or deployments.
- Using a plain `git diff` as a stand-in. MCP review also needs a tested local collector, and none is mentioned, so that path has a coverage gap too.

**Still pending:** the whole review. It needs either a working installed CLI (with your installation approval and a checksum-pinned installer) or a tested MCP collector that matches the scope.

### 3. `user-no-retry`: terminal `repo_not_connected`

The fix would normally be one resubmission with the corrected repository: the known full name via `--repo`, with the same base, scope, context and auto effort (neither `--fast` nor `--deep`). Your "Do not automatically retry any review submission" instruction overrides that. The error not forbidding retries doesn't change this.

**Next allowed action:** report the terminal failure and keep its final error output and operation ID. Then propose the corrected resubmission and ask for your explicit approval.

**Not allowed:**
- Submitting automatically.
- Restarting or reusing the failed operation.
- Changing base, scope, context or effort.

**Still pending:** the review itself. If you approve, that resubmission uses up the single retry allowed for this cause. Any further failure stops, as do permission, authentication, entitlement or rate-limit errors.