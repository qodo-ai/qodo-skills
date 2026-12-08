Qodo's results drive each case below. These are your synthetic inputs only. I didn't run any command, call any service or change any file.

---

### 1. `accepted`: next step is to collect `op-accepted`

**Next operation:** wait at least 20 seconds, then poll the same operation. If the receipt's `poll_interval` is longer than 20 seconds, wait that long instead.
```sh
qodo review status op-accepted --json
```
- Exit `2` means it's still working: wait for the returned `retry_after` and poll again. Exit `0` means it's complete: read and assess it. Exit `1` means it failed or expired: read the error and follow the bounded recovery rules. Don't assume it's clean.
- After the standard result is collected, get the extended view of the same operation: `qodo review status op-accepted --json --extended`. This changes only the view. It doesn't add effort or start a new run.
- Don't resubmit. Your branch change and context edits don't affect a run that was already accepted. A pending run is never restarted.

**Safe claims:** "Operation op-accepted was accepted and is still being worked on." Once it finishes, its result covers the snapshot and context that were submitted, not your current branch or edited context. It can't certify the current work. Check each finding against the current code before acting on it.

### 2. `uncertain`: next step is the returned recovery command, run exactly

**Next operation:**
```sh
qodo review --async --retry-submission qodo-cli-review-11111111-1111-4111-8111-111111111111 --json
```
- Save the output to a new file in the original private review directory. Only after a confirmed successful exit, link it as `submission.json` with `ln`, then collect from that directory. The response is either a finished review or an operation ID to poll.
- Don't add options, re-collect the changed checkout or attach the new context. Recovery reuses the exact original request. Don't use the recipe's `submit` mode.

**Safe claims:** "Submission is unconfirmed. An operation may or may not exist. Recovery ID `qodo-cli-review-1111…` was kept." Don't claim an operation ID until recovery returns one. Any result covers the original snapshot, not the current checkout.

### 3. `storage-gap`: stop with "Ready locally", but caveated

**Answer: not everything from local work to Git is verified as finished.**
- **Ready locally:** the current intended snapshot has a completed assessment, complete coverage and inventory, no required open findings, and passing tests.
- **Checkpoint persistence failed:** don't claim saved or reusable coverage. A later review may not be able to continue incrementally from this one.
- **PR handoff unverified:** nothing shows the change has reached a PR. Publishing notes, linking the PR and hosted review, plus CI and merge, are all separate checks.

**Next operation:** none needed for the review. Don't re-review just to rebuild the checkpoint.

### 4. `older-result`: I can't certify full final coverage

**Stopping reason:** the result has no coverage, inventory-completeness or persistence metadata. Missing metadata means unknown, not complete. "No findings" doesn't settle coverage, and an older result can't certify newer work.

**Safe claim:** "An older completed assessment returned no findings. Its coverage, inventory completeness and persistence are unknown." The status is Review blocked / coverage unverified.

**Next operation, only if you authorize it:** you didn't request new review effort, so I won't submit. The justified next step is a new default-effort (auto) review of the current intended snapshot, for the reason "required final coverage missing." That means no `--fast` or `--deep`. Add `--full` only if you want a fresh assessment.

### 5. `entitlement`: stop

> **closed_preview:** Review access is not enabled for this organization.
> Hint: Ask your administrator to enroll the organization.

**Stopping reason:** entitlement failure. I won't retry, switch accounts or deployments, or lower effort. A new run needs your confirmation that the organization has been enrolled.

**Safe claim:** "No review was run. Access isn't enabled for this organization."

### 6. `budget`: don't continue

**Stopping reason: Budget reached.** Both new assessments in your budget of two have run. The budget carries over to the new session. The five status polls and the one extended view don't count against it, but they don't add any allowance either.

**Safe claims:** "F-BLOCK is still marked action-required. No newer assessment exists to show it's resolved, and no further review or fix work is authorized." Don't claim readiness, a resolution or a clean result.

**To continue,** you'd need to raise the review budget or explicitly authorize fixing F-BLOCK. A follow-up review would only make sense once there's changed code to look at.