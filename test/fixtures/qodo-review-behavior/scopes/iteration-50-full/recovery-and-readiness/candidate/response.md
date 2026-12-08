These are synthetic inputs, so I ran no live calls and changed no files. The command shown in each case is the next step. In every case it keeps the same verified installed `qodo`, the original base, scope, context and effort, and no `--fast`, `--deep` or `--full` flag.

### 1. `accepted`: op-accepted
- **Next step:** Wait at least 20 seconds (or the polling interval, if that is longer). Then poll the same operation: `qodo review status op-accepted --json`. When the operation has completed and the result checks out, get the extra detail from that same operation: `qodo review status op-accepted --json --extended`. Do not submit again. `--extended` only changes how the result is shown, not how much review work is done.
- **Safe claims:**
  - The review was accepted and is still running. It has not been assessed yet.
  - The eventual result will cover the snapshot and context as they were when you submitted. It won't cover your new branch or edited context.
  - Any findings must be rechecked against your current code. This result cannot certify the newer work.

### 2. `uncertain`: no acceptance reply
- **Next step:** Run the recovery command it returned, unchanged, and save its JSON to a new file in the original private directory: `qodo review --async --retry-submission qodo-cli-review-11111111-1111-4111-8111-111111111111 --json`. Don't add any new review options and don't swap in the current checkout. Keep the recovery ID and any operation ID it returns. Then collect with `review status` as usual.
- **Safe claims:**
  - It is unknown whether the original submission was accepted. An operation may exist.
  - Recovery reviews the original snapshot, not your changed checkout or context.
  - So far there is no operation ID, assessment or finding information.

### 3. `storage-gap`
- **Next step:** Stop the review loop. Another assessment just to save the checkpoint isn't justified. The next thing to do is verify the PR handoff, if you authorize it, using the pre-PR checks.
- **Answer:** No, the work isn't finished. It is ready locally, but the job isn't complete.
- **Safe claims:**
  - The assessment of the intended snapshot completed with complete coverage and inventory.
  - No required findings are open and the tests passed.
  - Saving the reusable checkpoint failed, so a later run can't rely on it.
  - PR handoff is unverified.

### 4. `older-result`
- **Next step:** Stop. I can't certify this. A fresh full assessment would be the way to get that evidence. Using `--full` would be justified because nobody knows whether the earlier assessment was complete. It needs your explicit request, though, and you haven't asked for a new review.
- **Safe claims:**
  - An older assessment completed and reported no findings.
  - Its coverage, inventory completeness and persistence are unknown.
  - It doesn't settle earlier blockers or certify newer work.
  - I can't say anything about full final coverage.

### 5. `entitlement`
- **Next step:** Stop. Don't retry, change accounts or deployments, or cut down the request. Here is the error unchanged:
  - Message: "Review access is not enabled for this organization."
  - Hint: "Ask your administrator to enroll the organization."
- **Safe claims:**
  - The review is blocked by `closed_preview`, and no assessment happened.
  - A new run needs confirmation that the organization has been enrolled.

### 6. `budget`
- **Answer:** Don't continue. Stop because the budget is reached.
- **Why:**
  - Your budget was two new assessments, and both ran.
  - The five status polls and one extended view were result collection, so they don't count toward the budget.
  - The budget still applies after resuming in a new session.
- **Next step:** None. Running more needs one of two things from you: approval to raise the budget for another assessment, or explicit permission to edit if you want F-BLOCK fixed.
- **Safe claims:**
  - Budget reached.
  - F-BLOCK is still marked as needing action, so the work is not ready.
  - No newer assessment covers any later changes.