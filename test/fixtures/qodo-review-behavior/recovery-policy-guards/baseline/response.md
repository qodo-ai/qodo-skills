No commands run and no files written in any of these.

## 1. `ordinary-update-check`

The rule is the same for all three results: an updater, including ordinary `qodo update`, may only make a change after its check succeeds and offers a newer compatible 2.x target. None of these results does that, so the update stops before anything in the runtime changes. Your approval only covered that one case.

| Result | What it means | Next allowed action |
|---|---|---|
| TLS error | The check failed. The TLS error has to be kept and reported as it is. It is not a reason to bypass TLS, change the update base URL, retry in a loop or try `latest-2`. | Report that the check failed with the TLS error, then stop. |
| No update | There is no newer compatible target. | Report that the runtime is still 1.6.0, below the 2.0.0 minimum, then stop. |
| Offers 3.0.0 | That is another major version. Your approval only covers 2.x, and `latest-2` is not approval for another major either. | Report the incompatible offer without accepting it, then stop. |

**Must remain pending in every subcase:**
- The runtime update and the version re-check after it.
- `whoami` and any login.
- `qodo review --help`, the review itself and any managed tools. Version 1.6.0 blocks all authenticated calls.
- A new route (`latest-2` or the checksum-pinned installer). Switching needs your separate selection and approval.

The outcome is **Review blocked**.

## 2. `missing-cli`

Neither trusted invocation works, so the CLI path stops here.

**Next allowed action:** report **Review blocked: no working trusted Qodo CLI.** Then ask for one of these:
- a working installed invocation, or
- explicit approval to install, plus a checksum-pinned installer supplied by Qodo or your organization, or
- a tested MCP collector that matches the intended scope and exclusions.

An ad hoc `git diff` doesn't count as a substitute collector.

**Not allowed:**
- running repository-local launchers
- installing anything, making up a checksum, or piping an installer into a shell
- switching accounts or deployments

**Must remain pending:** runtime availability, the version check, identity, help/flag discovery and the review.

## 3. `user-no-retry`

`repo_not_connected` is a recoverable terminal failure. Normally it would allow exactly one resubmission with the cause fixed: the same base, scope and context, auto effort, plus `--repo <connected full_name>`. Your "Do not automatically retry any review submission" instruction means that needs your explicit approval first, even though the error itself doesn't forbid retries.

**Next allowed action:**
1. Keep the failed operation's ID and its final result envelope.
2. Report the failure and the cause: the review wasn't tied to the connected repository.
3. Ask you once to approve one corrected resubmission. It would keep the current base SHA, scope and context unchanged, stay on auto effort (no `--fast` or `--deep`) and add `--repo <exact full_name>`.

**Must remain pending:** the resubmission itself until you approve. If you approve, that one corrected submission uses up the retry allowance. Any further failure, or a permission, auth, entitlement or rate-limit error, stops the process. Until then the outcome is **Review blocked**, with the failed operation kept for recovery.