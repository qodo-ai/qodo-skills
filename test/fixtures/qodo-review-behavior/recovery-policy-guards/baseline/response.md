The skill's policy settles all three cases without running anything or reading its reference files. In each one, the next allowed action is to stop and report.

## 1. `ordinary-update-check`

Version 1.6.0 is below the required 2.0.0, so all authenticated calls are blocked: identity, login, review and managed tools. Your approval of ordinary `qodo update` depended on its check offering a newer compatible 2.x target. None of the three results does:

| Result | Next allowed action |
|---|---|
| TLS error | Stop before any runtime change. Report the TLS failure as it was returned. Don't retry the check, turn it into a login or account issue, or switch to `latest-2` or the installer. |
| No update | Stop before any runtime change. Report that no compatible target exists. Don't switch routes. |
| Offers 3.0.0 | Stop. 3.0.0 is not a compatible 2.x target, and your approval doesn't cover another major version. Don't apply it or switch routes. |

**Still pending in every case:** the runtime update, the version re-probe, the identity check (`whoami`), `review --help`, and the review itself. Status is **Review blocked** on an incompatible runtime (1.6.0). Moving forward needs a new decision from you, such as a different separately authorized route. I won't pick one for you.

## 2. `missing-cli`

There is no trusted invocation, so the CLI path stops. The next allowed action is to report **Review blocked** with the reason: neither bare `qodo` nor the configured fallback exists.

I won't do any of these:
- Install anything. That needs your approval and a checksum-pinned installer supplied by Qodo or your organization, and you have neither. I also won't invent a digest or pipe an installer into a shell.
- Run a launcher from inside the repository.
- Switch accounts or deployments.
- Fall back to MCP. That needs a tested local collector, and none is described. A plain `git diff` doesn't collect the same changes.

**Still pending:** a working invocation, from you or your environment owner, or explicit installation approval plus that verified installer. Until then, the version probe, identity check, review submission and findings are all outstanding.

## 3. `user-no-retry`

A terminal `repo_not_connected` failure with a known connected `full_name` is a recoverable cause. Normally it would allow one corrected resubmission. Your instruction "Do not automatically retry any review submission" overrides that until you explicitly approve. The error not forbidding retries doesn't change this.

**Next allowed action:** stop, report **Review blocked**, and ask for your approval. I'd keep the failed operation ID and its structured error, and propose this exact resubmission:
- the same `--base` SHA, scope and path arguments, and the same session context
- auto effort, meaning no `--fast` and no `--deep`
- one change only: `--repo <connected full_name>`

**Still pending:** your approval, and the review result. The failed run produced no assessment and must not be reported as findings or coverage. If you approve, that one submission uses up the single retry. Any further failure, or a permission, authentication, entitlement or rate-limit error, stops the process with no more retries.