The skill's rules apply to all six cases. I ran nothing: no Qodo calls, no file changes and no repository commands. Where a command appears below, it is the next step if this were real.

### 1. `accepted`: still running
**Next step:** Wait the 20 seconds the server asked for, then check the same operation once, asking for the extended view:
```sh
qodo review status op-accepted --extended --json
```
- **Exit `2`** means it's still running: wait the returned `retry_after`, then check `op-accepted` again.
- **Exit `0`** means it finished: read every finding plus the warnings and coverage information.
- **Exit `1`** means it failed, was canceled or expired: read the error and follow the limited recovery steps.
- **Do not:** start a new review to check progress or to get more detail. `--extended` only shows more stored detail. It doesn't run another review or change the effort level.
- **Branch and context changes:** They don't affect this run. It reviews the snapshot and context you submitted. Once it finishes, I'd check its findings against your current code.

**Claims you can make:** Operation `op-accepted` was accepted and is still running. No review has finished yet, so there are no findings to report. When it finishes, it covers only the snapshot you submitted, not your current branch or edited context.

### 2. `uncertain`: acceptance reply lost
**Next step:** Run the recovery command the CLI returned, exactly as given:
```sh
qodo review --async --retry-submission qodo-cli-review-11111111-1111-4111-8111-111111111111
```
- Don't add `--base`, context, path or effort options to it.
- Don't collect your current changed checkout in its place. The recovery reuses the exact request it kept.
- If it returns an operation ID, save that ID alongside the recovery ID, then check its status as in case 1.

**Claims you can make:** It's unknown whether the submission was accepted. It has not been confirmed as failed. There is no operation ID or result yet. Any result will cover the original snapshot, not your current checkout. Reviewing the new changes later is a separate decision that needs its own reason.

### 3. `storage-gap`: done, but the checkpoint wasn't saved
**Next step:** No further review is needed. A failed checkpoint save doesn't change the review itself. The remaining step is the PR handoff, which hasn't been checked.

**Is all local-to-Git work finished? No.**
- **Ready locally: yes.** The current intended snapshot has a finished review with complete coverage and inventory, no required open findings, and passing tests.
- **Checkpoint saving failed.** Don't claim a stored or reusable checkpoint. A later review may not be able to build on this one, so it may have to run in full.
- **PR handoff is not verified.** Before you open or update a PR, check that the code, base and scope you'll push match what was reviewed. Pushing or publishing needs your separate approval. If you want to claim the PR is clean on Qodo's hosted review, check that with `qodo-review-resolver`. CI and merge are separate checks.

### 4. `older-result`: certifying final coverage
**Stopping reason:** I can't certify full final coverage. The result doesn't include coverage, inventory-completeness or persistence information, and missing information counts as unknown, not complete. No findings doesn't mean full coverage. An older result also can't certify newer work unless it's shown to match the current snapshot.

**Claims you can make:** An older review finished and reported no findings for the snapshot it reviewed. Its coverage, whether its finding list was complete, and whether it was saved are all unknown.

**What would settle it:** A fresh review of the current intended snapshot. You haven't asked for one, so I'd only run it if you do.

### 5. `entitlement`: `closed_preview`
**Stopping reason:** Qodo returned this error:
> **closed_preview**: Review access is not enabled for this organization.
> Hint: Ask your administrator to enroll the organization.

- **Do not:** retry, switch accounts or deployments, remove context, or lower the effort level.
- **Before any new run:** you need to confirm the organization has been enrolled. Activation can take about ten minutes, and you don't need to log in again.

**Claims you can make:** No review ran. Review access isn't enabled for this organization. Passing identity checks doesn't mean the organization can run reviews.

### 6. `budget`: two of two reviews used
**Stopping reason:** The budget is reached. Both of the two new reviews you allowed have run. The budget still applies after resuming in a new session. The five status checks and the one extended view don't count against it.

**Should you continue? Not with more reviews unless you raise the budget.** F-BLOCK is still marked action-required, so the work isn't ready. Your options:
- **Fix F-BLOCK.** I'd need your approval to make the edit. Checking the fix with Qodo would need a third review, so you'd also need to raise the budget.
- **Make a decision on F-BLOCK.** If you think it's wrong, a stored dismissal needs your explicit approval and a reason backed by the code.
- **Stop here** and hand off with F-BLOCK still open, stated as such.

**Claims you can make:** The review budget of two is used up. F-BLOCK is still action-required, and there is no newer review or approval. The work is not ready locally.
