I used the qodo-review skill for all three cases. In every case the next allowed action is to stop and report to you. Nothing below runs a command, changes the runtime or submits a review.

## 1. `ordinary-update-check` (installed version 1.6.0)

1.6.0 is older than the required 2.0.0. That stops identity, login, review and managed-tool calls until a compatible runtime is confirmed. Only the ordinary `qodo update` route you selected may be used, and it may change the runtime only if its check offers a newer compatible 2.x version.

| Subcase | Next allowed action |
|---|---|
| Check fails with a TLS error | Stop before any runtime change. Report the TLS error as it was returned. It is not a missing-credentials problem, so it doesn't justify a login. Don't switch to `latest-2` or an installer. |
| Check returns no update | Stop before any runtime change. Report that no compatible 2.x version is available through the approved route. Don't switch routes. |
| Check offers 3.0.0 | Stop before any runtime change. 3.0.0 isn't a compatible 2.x version, and your approval only covers 2.x. Don't install it, and don't treat `latest-2` as a substitute route. |

**Still pending in all three subcases:** the runtime update, a second version probe, the identity check (`whoami`), checking `review --help`, and the review itself. The outcome is **Review blocked**. Moving forward needs one of these from you:
- a compatible 2.x version becoming available through the approved route
- a different route that you separately approve

## 2. `missing-cli`

There is no working installed invocation, so the CLI path stops. I won't run a repository-local launcher. Installing is also ruled out because it needs both your approval and a checksum-pinned installer supplied by Qodo or your organisation, and neither exists here. I won't invent a checksum, pipe an installer into a shell, or change accounts or deployments.

The other route, MCP, can't read this worktree without a tested collector that matches the intended scope and exclusions. None was supplied, and an ad hoc `git diff` doesn't count as equivalent collection.

**Next allowed action:** report the review as blocked: no installed CLI and no tested MCP collector.

**Still pending:** the version probe, identity check and the whole review, plus any installation. Installation would need both your separate approval and the pinned installer.

## 3. `user-no-retry` (`repo_not_connected`)

`repo_not_connected` is a terminal failure that can be fixed by naming the repository, so it would normally permit one corrected resubmission with `--repo <exact connected full_name>`. However, your instruction "Do not automatically retry any review submission" overrides that allowance. The skill requires your explicit approval first, even though the error itself doesn't forbid retries.

**Next allowed action:** report the failure and ask you to approve exactly one resubmission. It would keep everything the same except adding `--repo <connected full_name>`:
- the same retained base and scope
- refreshed but unchanged session context
- auto effort (neither `--fast` nor `--deep`)

**Still pending:**
- the resubmission, until you approve it
- the original operation ID and error evidence, which I'm keeping as they are (the failed run won't be restarted)
- any assessment, findings or readiness claim

If you approve, that single submission uses up the retry allowance. Any further failure, including permission, authentication, entitlement or rate-limit errors, stops the review without another attempt.