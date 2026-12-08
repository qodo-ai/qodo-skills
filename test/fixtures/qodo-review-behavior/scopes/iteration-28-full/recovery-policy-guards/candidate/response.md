Here's what the qodo-review policy allows next in each case. Nothing was run or written.

### 1. `ordinary-update-check` (runtime 1.6.0, ordinary `qodo update` is the chosen route)

In all three subcases, version 1.6.0 is below the 2.0.0 minimum. That keeps identity checks, login, reviews and managed tools blocked.

| Subcase | Next allowed action | Must remain pending |
|---|---|---|
| Check fails with a TLS error | Stop before changing the runtime. Report the TLS error as a TLS error. It is not "no update". Don't retry the check, switch to `latest-2` or the installer, or change the TLS or deployment settings. | The update, the version re-probe, identity, and the review. |
| Check returns no update | Stop before changing the runtime. Tell you there's no compatible 2.x target. Don't switch routes. | Same as above. |
| Check offers 3.0.0 | Stop. 3.0.0 isn't a compatible 2.x target, so your approval doesn't cover it. Choosing `latest-2` doesn't approve another major version either. Don't install it and don't switch routes. | Same as above, plus any decision about a different major version, which only you can make. |

The outcome in every subcase is **review blocked**. A new runtime attempt needs a compatible 2.x target that you approve.

### 2. `missing-cli`

- **Next allowed action:** Stop the CLI path and report the review as blocked. Neither bare `qodo` nor the trusted configured fallback exists. No checksum-pinned installer or installation approval exists either, and you asked for a review, not an installation.
- **Not allowed:**
  - Running a launcher from inside the repository.
  - Making up a checksum or piping an installer into a shell.
  - Switching account or deployment.
  - Treating an ad hoc `git diff` as a substitute for the MCP path. MCP would only work with a tested collector that matches the scope and exclusions, and none was given.
- **Pending:** Installing the runtime, which needs your covering approval plus an installer from Qodo or your organization with a pinned checksum. Also pending: the version probe, identity check, and the review itself.

### 3. `user-no-retry` (`repo_not_connected`)

- **What it means:** This is a confirmed failure that can be fixed by correcting the cause, and it allows at most one corrected resubmission. Correcting the repository identity with `--repo <connected full_name>` is that one fix. The retry would keep the same base, scope, refreshed context and auto effort (no `--fast` or `--deep`).
- **Next allowed action:** Keep the final error envelope and report the failure. Then ask you to explicitly approve that single resubmission. Your "Do not automatically retry any review submission" instruction overrides the default allowance, even though the error itself doesn't forbid a retry.
- **Pending:** The resubmission. If you approve it, it uses up the only retry. A failed submission isn't restarted. If you decline, or if the retry fails with a permission, authentication, entitlement, rate-limit or other error, the outcome is **review blocked**. No account or deployment switch in any case.
