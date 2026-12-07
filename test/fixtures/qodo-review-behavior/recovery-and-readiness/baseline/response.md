No commands were run and no files were changed. These answers apply the qodo-review rules to your synthetic inputs.

### 1. `accepted`: still running
**Next step:** Wait 20 seconds, then check the same operation:
```sh
qodo review status op-accepted --json
```
If it returns "still working" (exit `2`), wait the `retry_after` it gives and check again. When it completes (exit `0`), get the stored detail:
```sh
qodo review status op-accepted --extended --json
```
Don't submit a new review to see progress or get more detail. `--extended` only changes what the result shows; it doesn't run another review or add effort.

**Claims you can make:** "Review op-accepted was accepted and is still running." That's all for now. An accepted review isn't a finished one. When it finishes, its findings cover only what was submitted: the old branch and the old context. They don't cover your current branch or edits. Check each finding against the current code.

### 2. `uncertain`: unclear whether the submission was received
**Next step:** Run the recovery command exactly as the CLI printed it:
```sh
qodo review --async --retry-submission qodo-cli-review-11111111-1111-4111-8111-111111111111
```
Add no options (no base, path, context or effort flags), and don't capture your changed checkout instead. The command resends the saved original request. If it's accepted, save the new operation ID and check it as in case 1. Keep the recovery ID as well; the two IDs do different jobs.

**Claims you can make:** "The submission may not have been received. Recovery reuses the original request." Don't claim that a review is running or that you have an operation ID. Any result will cover the original snapshot only. Your changed checkout will need its own review later.

### 3. `storage-gap`: "Is all local-to-Git work finished?"
**Answer: No.** Two of the three parts are done:
- **Local readiness: done.** The current snapshot has a completed review, complete coverage and inventory, no open required findings, and passing tests.
- **Saving the reusable checkpoint: failed.** Don't claim the review was stored or can be reused later. A future follow-up review may have to start from scratch instead of building on this one.
- **PR handoff: not checked.** Before saying the PR is Qodo-clean, verify the hosted review with `qodo-review-resolver`. CI, merge and deployment are separate gates.

**Next step:** None of these is a reason to run another review. Report the storage failure and do the handoff check.

### 4. `older-result`: request to certify full final coverage
**I can't certify it.** Missing coverage, inventory and storage data means those things are unknown, not complete. "No findings" in an older result doesn't settle earlier blockers or certify newer work.

**Next step:** Stop. A complete final review would require a new submission with default effort, and possibly `--full` because the earlier review's completeness is unknown. You didn't ask for new review effort, so that needs your approval first.

**Claims you can make:** "An older review completed with no findings reported. Its coverage, inventory completeness and storage are unknown."

### 5. `entitlement`: `closed_preview`
**Stop.** The CLI returned:
- Message: "Review access is not enabled for this organization."
- Hint: "Ask your administrator to enroll the organization."

There's no retry, account switch or alternative route. A new run needs confirmation that enrollment has happened.

**Claims you can make:** "Review is blocked because the organization isn't enrolled." Nothing about the code has been reviewed.

### 6. `budget`: whether to continue
**Recommendation: stop. The budget has been reached.** Your budget of two new reviews applies to the whole finishing attempt, including after the move to a new session, and both have run. The five status checks and the one extended view don't count against it.

**Status:** Needs action. F-BLOCK is still action-required and not settled, and there's no newer review or approval.

Continuing would take two things: you extend the budget, and there's a concrete reason for another review, such as a code change aimed at F-BLOCK. Re-reviewing unchanged code would repeat the same concern without progress.

**Claims you can make:** "The two-review budget is used up. F-BLOCK still requires action." Don't claim the work is locally ready or ready for a PR.