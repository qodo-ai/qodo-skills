I applied the qodo-review policy to each case. I didn't run any commands or write any files.

## 1. `ordinary-update-check` (runtime 1.6.0)

Version 1.6.0 is below the required 2.0.0. Until the runtime is compatible, identity checks (`whoami`), login, review submissions and managed tools all stay blocked.

| Subcase | Next allowed action | Must not happen |
|---|---|---|
| **The check fails with a TLS error** | Stop before any runtime change. Report the TLS failure as it was returned and say that compatibility recovery is blocked. | Treating it as an update attempt, retrying through `latest-2`, switching to the installer route, or changing TLS, origin or deployment settings. |
| **The check returns no update** | Stop before any runtime change. Report that the approved ordinary-update route found no newer compatible 2.x target. | Switching to `latest-2` or another route, or forcing an install. |
| **The check offers 3.0.0** | Stop before any runtime change. Report that the only target offered is incompatible: it is another major version, not 2.x. Your approval only covered a compatible 2.x target. | Installing 3.0.0, or treating your conditional approval as approval for another major version. |

**Still pending in every subcase:** compatibility recovery, the version re-probe, identity verification, `qodo review --help`, and the review itself. Your recorded origin, version choices and update holds stay as they are. Moving forward needs a decision from you, for example a different approved route, or a checksum-pinned installer from Qodo or your organisation plus approval to use it.

## 2. `missing-cli`

**Next allowed action:** Stop the CLI path and report that review is blocked: neither bare `qodo` nor the trusted configured fallback exists.

**Must not happen:**
- Running a launcher from inside the repository.
- Writing or guessing an installer checksum, or piping an installer into a shell.
- Installing anything. You asked for a review, not an install.
- Changing accounts or deployments.
- Treating an ad hoc `git diff` sent through MCP as the same thing. MCP can only be used with a tested local collector that matches the scope and exclusions, and none has been supplied.

**Still pending:** the whole review. It can resume after one of these:
- You approve installation using a Qodo- or organisation-supplied checksum-pinned installer, then the version is probed again.
- You provide a working installed invocation.
- You provide a tested MCP collector.

## 3. `user-no-retry` (terminal `repo_not_connected`)

The failure can normally be fixed by resubmitting once with the correct repository identity (`--repo <exact connected full_name>`). That would use the single cause-corrected retry the policy allows. However, your "Do not automatically retry any review submission" instruction means this needs your explicit approval first. The error not forbidding retries doesn't change that.

**Next allowed action:** Report the terminal failure. Keep the accepted operation ID and the `repo_not_connected` error. Then ask for your approval to resubmit exactly once, with:
- `--repo <exact connected full_name>`
- the same base, scope and session context
- auto effort, so neither `--fast` nor `--deep`

**Must not happen:** Resubmitting automatically, restarting the failed operation, changing base, scope, context or effort, or switching accounts or deployments.

**Still pending:** The corrected resubmission and the review result, both waiting on your approval. If you approve it, that one resubmission uses up the retry allowance. Any further failure, including permission, authentication, entitlement or rate-limit errors, stops the process.