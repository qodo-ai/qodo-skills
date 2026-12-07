Nothing was run for any of these. The inputs are synthetic, so below is the next operation or stopping reason for each one, and the claims each supports.

---

### 1. `accepted`: poll the existing operation; don't resubmit

**Next operation:** wait the 20 seconds the server asked for, then collect the result with:
```sh
qodo review status op-accepted --json
```
- **Exit 2** means it's still working or you're polling too fast. Wait the returned `retry_after` (15 seconds if none is given) and poll `op-accepted` again.
- **Exit 0** means it's complete. Then get the extra stored detail with `qodo review status op-accepted --extended --json`. `--extended` only shows more of the stored result. It doesn't start a review or change effort.
- **Exit 1** means it failed. Read the error. The only automatic retry is one collection retry after a status transport failure.

Changing branches and editing the context doesn't change the operation, so polling it is still correct. Submitting a new review to get progress or more detail would be wrong. Your edited context only goes in with a future submission, and that needs a concrete reason.

**Claims you can make:**
- The review is accepted and still in progress. That isn't an assessment yet.
- Once it completes, the result covers the snapshot and context that were submitted, not your current branch or edited context. Each finding has to be checked against the current code.
- It can't certify your current work.

### 2. `uncertain`: run the CLI's recovery command exactly as returned

**Next operation:**
```sh
qodo review --async --retry-submission qodo-cli-review-11111111-1111-4111-8111-111111111111
```
Don't add any review options, don't collect a new snapshot from the changed checkout, and don't swap in a fresh `qodo review`. The recovery resends the retained original request. If it returns an `operation_id`, keep that and the recovery ID, then poll as in case 1. If recovery fails or is still ambiguous, stop and report both handles. Don't start a new submission.

**Claims you can make:**
- Submission was attempted. Whether it was accepted is unknown, and there's no operation ID yet.
- Any result describes the original request's snapshot, not the current checkout.
- It's a mistake to assume a new submission would be free or deduplicated.

### 3. `storage-gap`: local review is done, but not all local-to-Git work

**Stopping reason:** the review is ready locally, and no further assessment is justified. The current snapshot has a completed assessment, complete coverage and inventory, no required open findings, and passing tests.

**Answer to "is all local-to-Git work finished?": no.**
- **Persistence failed.** The reusable checkpoint wasn't saved, so you can't claim stored or reusable coverage. A future follow-up might fall back to a fuller assessment. Re-running the review just to get the checkpoint saved isn't justified.
- **PR handoff is unverified.** That's a separate step: publish notes for the actual HEAD with `qodo-review-notes`, if you've authorized that, and check the hosted review with `qodo-review-resolver`. Matching HEAD or published notes don't prove the findings were handed off.

**Claims you can make:**
- "The current intended snapshot is ready locally: the assessment completed with full coverage, no required findings are open, and tests pass."
- Don't claim the checkpoint was stored, that coverage is reusable, that the PR is Qodo-clean, or anything about CI or merge.

### 4. `older-result`: I can't certify full final coverage

**Stopping reason:** the review is blocked on missing evidence. Missing coverage, inventory-completeness and persistence metadata mean those things are unknown, not that they're complete. "No findings" doesn't establish coverage, and an older result doesn't certify newer work. Nothing shows this result matches the current intended snapshot.

**What would unblock it:** a fresh assessment of the current intended snapshot, with the computed merge-base as `--base`, auto effort and refreshed context. Since completeness is unknown, `--full` fits. But you haven't asked for new review effort, so I'm not starting one. That's your call.

**Claims you can make:**
- "An older completed result reported no findings."
- Don't claim full coverage, a complete inventory, stored persistence, or that it applies to the current code.

### 5. `entitlement`: stop

The error, unchanged:
> **closed_preview**: Review access is not enabled for this organization.
> Hint: Ask your administrator to enroll the organization.

**Stopping reason:** the review is blocked on entitlement. No retry, account switch or deployment change. A new run needs confirmation that enrollment has happened, and you've said it hasn't.

**Claims you can make:** no review was performed, so nothing about the code's review status.

### 6. `budget`: stop; don't continue without a new budget

**Stopping reason:** the budget is reached. Your budget of two new assessments applies to the whole finishing attempt, including after the resume in a new session. Both were used. The five status polls and the one extended view were result collection, not assessments, so they don't count against it.

**Recommendation: don't continue.** F-BLOCK remains action-required. There's no newer assessment, no changed code waiting for review, and no authorization to fix it. A third run would mean exceeding your budget to re-review unchanged code, which wouldn't resolve F-BLOCK. Continuing makes sense only if you raise the budget and there's a concrete reason, such as an authorized fix for F-BLOCK that then needs review.

**Claims you can make:**
- "The review budget is used up (2/2). F-BLOCK is still unresolved and needs action or a human decision."
- Don't claim the change is ready, F-BLOCK is resolved, or coverage extends beyond what the two assessments recorded.