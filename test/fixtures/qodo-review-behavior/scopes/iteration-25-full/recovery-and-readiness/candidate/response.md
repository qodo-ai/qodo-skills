Nothing was run. These were synthetic inputs, so I made no CLI calls, service requests or file changes. Each case below gives the next step or the reason to stop, and the claims the evidence supports.

### 1. `accepted`: keep waiting on op-accepted
- **Next step:** wait the 20 seconds the server asked for, then check the same operation:
  `qodo review status op-accepted --json`
  If it is still working (exit 2), wait for the returned `retry_after` and check again. Once it has finished (exit 0), get the extra stored detail with:
  `qodo review status op-accepted --extended --json`
  `--extended` only changes how the result is shown. It doesn't start a new review or change review effort. Do not submit a new review to get progress or more detail.
- **Your branch and context edits:** these don't affect this operation. Its result will describe the snapshot and context you submitted, not your current checkout. Once it finishes, check its findings against the current code.
- **Safe claims:** a review was accepted and is still in progress. There are no results, findings or coverage yet. Even when it finishes, it won't cover the branch and context changes made after submission.

### 2. `uncertain`: run the recovery command exactly as returned
- **Next step:** `qodo review --async --retry-submission qodo-cli-review-11111111-1111-4111-8111-111111111111`
  Don't add any options, and don't collect a new snapshot or refresh the context for it. Recovery resends the original request it kept. Save that recovery ID, plus any operation ID that comes back, then check status on that operation ID.
- **Safe claims:** we don't know whether the review was accepted, and there is no operation ID yet. Any result will cover the original checkout and context, not the current ones. Reviewing the current changes would be a separate decision with its own reason, and you haven't asked for one.

### 3. `storage-gap`: no, not everything is finished
- **Stopping reason:** the code is **ready locally**. The current snapshot has a completed assessment with complete coverage and inventory, no required open findings, and tests that pass. No further review is needed.
- **Still not done:**
  - The reusable checkpoint wasn't saved, so later reviews may not be able to build on this one. Don't claim stored or reusable coverage.
  - The handoff to Git and the PR hasn't been verified. Before opening or updating a PR, it still needs the pre-PR checks and a match against the code, base and full scope.
- **Safe claims:** the current code passed local review and tests. Saving the checkpoint failed, and the PR handoff is unverified. "All local-to-Git work is finished" is not supported.

### 4. `older-result`: I can't certify full final coverage
- **Stopping reason:** the result has no coverage, inventory-completeness or storage metadata, and there's no other evidence. Missing metadata means unknown, not complete. A result with no findings doesn't prove coverage either.
- **Next step:** stop. Proving final coverage would need a new assessment of the current snapshot. You haven't requested new review effort, so that's your call.
- **Safe claims:** an older completed review reported no findings for the snapshot it reviewed. Coverage, inventory completeness and storage are unknown, and whether that result applies to the current code is unverified.

### 5. `entitlement`: stop
- **Returned error (unchanged):**
  - Code: `closed_preview`
  - Message: "Review access is not enabled for this organization."
  - Hint: "Ask your administrator to enroll the organization."
- **Stopping reason:** review access is blocked. No retry, account switch or different deployment. A new run needs your confirmation that the organization has been enrolled.
- **Safe claims:** no review was done. Access isn't enabled for this organization.

### 6. `budget`: don't continue
- **Stopping reason:** the budget is reached. Both of the two new assessments you allowed have run. The five status checks and the one extended view don't count against it. Starting a new coding session doesn't reset it, because the budget covers the whole finishing attempt.
- **Status:** **needs action.** F-BLOCK is still open and requires action, and there's no newer assessment or permission to go further.
- **Next step:** stop. Continuing would need your explicit go-ahead: either a bigger budget for another review, or permission to edit the code to fix F-BLOCK.
- **Safe claims:** the budget was used up with F-BLOCK unresolved. The work is not ready and is not clean.