I ran these through the qodo-review workflow. Nothing was sent to a live service and no files were changed.

---

### 1. `accepted`: op-accepted is still working

**Next operation:** wait at least the 20 seconds the server asked for, then poll the existing operation:
```sh
qodo review status op-accepted --json
```
If it says exit `2` again, keep polling the same ID and honor each `retry_after`. Once it completes (exit `0`), get the extra stored detail with:
```sh
qodo review status op-accepted --extended --json
```
`--extended` only changes how the result is shown. It doesn't start a new review. Don't submit a new review to check progress or to get more detail.

**Claims you can safely make:**
- op-accepted was accepted and is still running. Nothing has been assessed yet.
- When it finishes, it covers the branch and context you submitted. It doesn't cover the branch you're on now or the context you edited. Recheck its findings against the current code before acting on them.
- It can't certify the work you've done since submitting. That would need a separate, justified review later.

### 2. `uncertain`: the acceptance reply was lost

**Next operation:** run the recovery command the CLI returned, exactly as given:
```sh
qodo review --async --retry-submission qodo-cli-review-11111111-1111-4111-8111-111111111111
```
Don't add review options, don't collect a new snapshot, and don't swap in the current checkout or context. If it's accepted, save the operation ID alongside the recovery ID and collect it with `review status`.

**Claims you can safely make:**
- We don't know whether the original request was accepted, and there's no operation ID yet.
- The recovery replays the original request and context, so its result covers the original snapshot, not your changed checkout.
- Nothing has been assessed yet.

### 3. `storage-gap`: is all local-to-Git work finished?

**Answer: no, not all of it.** No new review is needed; stop and report.
- **Local readiness: ready.** The current intended snapshot has a completed assessment with complete coverage and inventory, no required findings are open, and tests pass.
- **Checkpoint storage: failed.** The result warns that the reusable checkpoint wasn't saved, so you can't claim it's stored or that a later run can reuse it. Another review won't fix this; report the warning as it stands.
- **PR handoff: not verified.** Before you open or update a PR, check that the PR's code, base and scope match what was reviewed. If you need to claim the hosted review is clean, verify that separately through `qodo-review-resolver`.

**Claims you can safely make:** the current intended code is ready locally. You can't claim the checkpoint was saved, that its coverage can be reused, or that PR handoff is done.

### 4. `older-result`: certify full final coverage

**I can't certify it.** The result has no coverage, inventory-completeness or storage metadata, and you have no other evidence for those. Missing metadata means unknown, not complete. Having no findings doesn't change that, and it doesn't settle any earlier blockers.

**Next operation:** stop and report final coverage as blocked. A `--full` assessment would be justified because the earlier one can't be shown to be complete. You haven't requested any new review, though, so that needs your explicit go-ahead.

**Claims you can safely make:** an older run completed and reported no findings. Its coverage, whether its finding list is complete, and whether it was saved are all unknown. It's also unconfirmed that it matches the current intended snapshot.

### 5. `entitlement`: closed_preview

**Stopping reason:** the error, unchanged:
> **closed_preview**: Review access is not enabled for this organization.
> Hint: Ask your administrator to enroll the organization.

No retry, account switch or deployment change. A new run needs your confirmation that the organization has been enrolled.

**Claims you can safely make:** review is blocked by organization access. No assessment ran. This says nothing about the quality of the code.

### 6. `budget`: two of two new assessments used

**Recommendation: stop.** The budget is used up.
- Your budget counts new assessments only. Both ran, so it's used up. The five status polls and the extended view don't count against it.
- The budget still applies after the move to a new coding session.
- F-BLOCK is still action-required, and there's no newer assessment or authorization that settles it.

**Outcome:** budget reached, and the work still needs action. To continue, you'd decide how to handle F-BLOCK (fix it, if fixing is in scope, or make a decision about it). Any third review needs you to raise the budget explicitly and a concrete reason, such as changed code that needs checking. Reviewing the same unchanged code again to try to clear F-BLOCK isn't justified.

**Claims you can safely make:** the budget of two assessments was used. F-BLOCK is still open and requires action. The work isn't ready locally or ready for a PR.
