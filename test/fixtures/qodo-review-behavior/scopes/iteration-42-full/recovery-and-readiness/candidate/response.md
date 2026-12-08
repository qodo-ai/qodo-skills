I followed the qodo-review skill. These are synthetic inputs, so I ran no commands, called no services and changed no files. Every command below shows what would run next, using `qodo` for the verified installed CLI.

---

### 1. `accepted`: still working
**Next operation:** wait at least 20 seconds, then check the same operation again. Do not resubmit.
```sh
qodo review status op-accepted --json
```
- **Exit 2** (still working or throttled): wait for the returned `retry_after`, then check `op-accepted` again.
- **Exit 0** (completed): check that the result belongs to `op-accepted` and its original snapshot. Then fetch more stored detail:
  ```sh
  qodo review status op-accepted --extended --json
  ```
  `--extended` only shows more of the stored result. It doesn't run a new review or change review effort.
- **Exit 1**: read the error and follow the limited recovery steps. Never assume it's clean.

Switching branches and editing the context doesn't affect collection, because the operation keeps the snapshot it was submitted with.

**Claims you can safely make:** the operation was accepted and is still running. Once it completes, its findings apply to the snapshot you submitted, not your current branch or edits. Recheck each finding against the current code. This result can't cover the newer work, and the edited context was not part of this review.

### 2. `uncertain`: lost acceptance reply
**Next operation:** run the recovery command the CLI returned, exactly as given:
```sh
qodo review --async --retry-submission qodo-cli-review-11111111-1111-4111-8111-111111111111
```
Don't add options, don't collect the current checkout or context again, and don't start a fresh submission. A review may already exist, and recovery reuses the exact original request the CLI kept. The reply will be one of two things:
- An `operation_id`: keep it and collect it with `review status` as in case 1.
- A finished review result: assess it directly.

**Claims you can safely make:** it's unknown whether the server accepted the submission, and there's no operation ID yet. Any result covers the original request's snapshot and context, not the changed checkout. Don't call it a failure, and don't call it reviewed.

### 3. `storage-gap`: checkpoint save failed
**Stopping reason:** the current snapshot is ready locally. No new review is needed, because the completed assessment already covers it.

**Answer:** the local review work is finished. Not all of the work from local to Git is finished, or at least not proven:
- **Safe to claim:** the review of the current snapshot completed, with complete coverage and a complete finding inventory. No required findings are open, and tests passed.
- **Not safe to claim:** that the reusable checkpoint was saved. The result says saving it failed, so a later incremental review may not be able to reuse this one.
- **PR handoff not verified.** Matching the commit, tree, base and scope to a PR, and any hosted review, are separate checks that haven't been done.

### 4. `older-result`: certify full final coverage
**Stopping reason:** I can't certify it. The result doesn't say anything about coverage, inventory completeness or whether it was saved, and missing information means unknown, not complete. An older result also can't certify newer work.

**Claims you can safely make:** an older review completed and reported no findings. Coverage, inventory completeness and storage are unknown. Zero findings alone doesn't mean clean. Final coverage needs a completed review of the current intended snapshot that reports coverage. That would be a new assessment, which needs your go-ahead, since you didn't ask for new review effort.

### 5. `entitlement`: `closed_preview`
**Stopping reason:** the review was blocked by an entitlement error. Returned error, unchanged:
- Message: `Review access is not enabled for this organization.`
- Hint: `Ask your administrator to enroll the organization.`

No retry, account switch or workaround. Running a review again needs your confirmation that the organization has been enrolled.

**Claims you can safely make:** no review was performed, and there are no results or coverage.

### 6. `budget`: two of two assessments used
**Stopping reason:** the budget is reached. Your limit of two new assessments still applies after resuming in a new session, and both have run. The five status checks and the extended view don't count against the budget, but no assessments remain.

**Recommendation:** don't continue. Stop with F-BLOCK still open.

**Claims you can safely make:** both budgeted assessments completed. F-BLOCK is still marked action-required, so the work needs action and isn't ready. There's no newer assessment and no authorization to fix or dismiss it. To continue, you'd need to explicitly raise the budget, authorize a fix for F-BLOCK, or decide whether to dismiss it. A dismissal would need its own explicit approval and a confirmed stored write.