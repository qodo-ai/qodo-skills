I ran the qodo-review skill against your six synthetic cases. Nothing live was called and no files were touched. The commands below are the next operations, not things I ran.

### 1. `accepted`: op-accepted is still working
**Next operation:** wait the 20 seconds the server asked for, then poll the same operation:
```sh
qodo review status op-accepted --json
```
Keep polling with the server's `retry_after` until the result is terminal. Once it completes, get the extra stored detail with:
```sh
qodo review status op-accepted --extended --json
```
- Don't submit a new review to check progress or get more detail. Changing branches doesn't stop you polling by operation ID.
- `--extended` only changes how much of the result you see. It doesn't change effort or start a new run.

**Safe claims:**
- "op-accepted was accepted and is still running." It is not a completed assessment yet.
- Once complete, its result covers only the snapshot and context you originally submitted. It doesn't cover the new branch or your context edits. If that newer work needs review, that's a separate submission later, with refreshed context and a stated reason.

### 2. `uncertain`: the acceptance reply was lost
**Next operation:** run the recovery command exactly as the CLI returned it:
```sh
qodo review --async --retry-submission qodo-cli-review-11111111-1111-4111-8111-111111111111
```
- Don't add any options and don't collect the changed checkout. Recovery replays the original request you kept.
- If it's accepted, record the new operation ID next to the recovery ID and poll it as in case 1.

**Safe claims:**
- "Whether the submission was accepted is unknown. No operation ID exists yet."
- Any result you eventually get covers the original snapshot and context, not the current checkout.

### 3. `storage-gap`: is all local-to-Git work finished?
**No.** You're only partly done.
- **Next operation:** no new assessment. A failed checkpoint save isn't a reason to pay for another review.
- **Stopping reason:** the local review is ready, but checkpoint storage failed and the PR handoff is unverified.
- PR handoff is a separate step that needs your authorization. It means publishing notes with `qodo-review-notes` for the actual HEAD and checking the hosted review with `qodo-review-resolver`.

**Safe claims:**
- "Ready locally": the current intended snapshot has a completed assessment with full coverage and a complete inventory, no required findings are open, and tests pass.

**Not safe to claim:**
- That the checkpoint was stored or that its coverage can be reused.
- That the PR handoff is done or that the hosted Qodo review is clean.
- That CI, merge or release has passed.

### 4. `older-result`: certify full final coverage
**I can't certify it.** The result has no coverage, inventory-completeness or persistence data, so those three things are unknown, not proven. "No findings" on an incomplete or older result doesn't certify the final snapshot.
- **Stopping reason:** the review is blocked on missing final-coverage evidence. No new effort was requested, so I wouldn't submit.
- Missing final coverage is a valid reason for a new assessment. If you approve one, it should be a `--full` run on the current intended snapshot, because the earlier assessment can't be shown to be complete.

**Safe claims:**
- "An older completed result reported no findings. Its coverage, inventory completeness and persistence are unknown."

### 5. `entitlement`: closed_preview
**Stopping reason:** stop with no retry, no account or deployment switch and no lowered effort. Show the error unchanged:
- `closed_preview`: "Review access is not enabled for this organization."
- Hint: "Ask your administrator to enroll the organization."

A new run needs your confirmation that the organization has been enrolled.

**Safe claims:**
- "No review was performed. Review access isn't enabled for this organization."

### 6. `budget`: two of two assessments used
**Don't continue.** The budget is reached.
- Both assessments you allowed have run. The budget still applies after the move to a new coding session.
- The five status polls and the one extended view don't count as assessments. Even so, there's nothing left to collect.
- F-BLOCK is still action-required, and no newer assessment or authorization exists.

**Next step is yours:**
- Decide how to handle F-BLOCK: fix it or dismiss it with a stated reason.
- If you want it re-checked, explicitly raise the budget first.

**Safe claims:**
- "Budget reached: two of two assessments used. F-BLOCK remains action-required, so the change is not ready locally or for a PR."