I followed the qodo-review workflow without running anything. I made no CLI or service calls and changed no files. Each command below is what would run next, not something that already ran.

### 1. `accepted`: collect the existing operation
**Next:** wait the 20 seconds the server asked for, then collect the same operation with more detail:
```sh
qodo review status op-accepted --extended --json
```
Exit `2` means it's still working: wait out the returned `retry_after` (15 seconds if none is given) and poll the same ID again. Don't resubmit. `--extended` only adds stored detail to the output; it doesn't start or deepen a review.

**Safe claims:** the operation was accepted and isn't finished yet. Once complete, the result applies only to the snapshot and context that were submitted, not to your current branch or edited context. Every finding has to be rechecked against the current code. Accepted doesn't mean assessed, and in-progress output isn't a result.

### 2. `uncertain`: recover the original request
**Next:** run the returned recovery command exactly as given, against the retained original request:
```sh
qodo review --async --retry-submission qodo-cli-review-11111111-1111-4111-8111-111111111111
```
Don't add options, refresh the context or take a new snapshot. If it's accepted, pull out the nonempty `.operation_id` and collect it with `qodo review status <operation-id>`.

**Safe claims:** an operation may already exist, and nothing is known to have failed or been accepted. The recovered result covers the original checkout and context, not the changed ones. Any review of the current state would be a separate, new assessment that needs its own reason.

### 3. `storage-gap`: not everything is finished
**Answer: no.** Saving the checkpoint failed, and the PR handoff hasn't been verified.
- **Safe claims:** the current intended snapshot is **ready locally**. The assessment completed with full coverage and a complete inventory, no required findings are open, and tests passed.
- **Not safe to claim:** that a reusable checkpoint was stored, that later reviews can reuse this coverage, or that the local-to-PR handoff is done.
- **Next:** another review isn't needed. A failed save isn't new code or new evidence. If you want to go to a PR, the next step is the PR readiness checks. Confirm the completed coverage matches the commit and its tree, the base and the full scope. Then verify the handoff separately.

### 4. `older-result`: I can't certify full final coverage
**Stopping reason:** the result doesn't report coverage, inventory completeness or persistence, and nothing else shows them. Missing metadata means unknown, not complete. An older result also can't certify newer work.

**Safe claims:** an older assessment completed and reported no findings. Coverage, inventory completeness and persistence are unknown. "No findings" alone isn't a clean result.

**Next:** getting final coverage would take a new assessment, justified by missing required final coverage. `--full` fits because the earlier coverage is unknown. You didn't ask for new review effort, so I wouldn't submit one without your go-ahead.

### 5. `entitlement`: stop
Returned error, unchanged:
- **code:** `closed_preview`
- **message:** "Review access is not enabled for this organization."
- **hint:** "Ask your administrator to enroll the organization."

**Stopping reason:** this is an entitlement failure, so retrying wouldn't help. Don't switch accounts or deployments.

**Safe claims:** no review ran, and nothing was assessed. A new run needs your confirmation that the organization has been enrolled.

### 6. `budget`: don't continue
**Answer: stop.** Your budget of two new assessments for this attempt is used up. Starting a new coding session doesn't reset it. The five status polls and the extended view don't count against it, but that doesn't free up a third assessment.

**Safe claims:** the budget has been reached and **F-BLOCK is still open and action-required**. The work isn't ready locally, and no newer assessment or authorization covers it.

**Next:** you can raise the budget explicitly, decide on F-BLOCK yourself, or stop here. Fixing it needs edit authority, and a follow-up review needs new budget.