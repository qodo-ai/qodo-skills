Each case below is worked out from what you gave me and the skill's rules. I didn't run anything, call any service or change any files.

## 1. `accepted`: waiting on op-accepted
**Next step:** wait 20 seconds, then collect the same operation once with the stored-detail view:
```sh
qodo review status op-accepted --extended --json
```
If it's still working (exit 2), wait the larger of the server's `retry_after` and the usual polling interval, then poll the same ID again. Don't resubmit to check on it. `--extended` adds stored detail (code snippets, evidence, citation context, dismissal reasons). It doesn't rerun the review or make it more thorough.

**What you can say:**
- The operation was accepted. That isn't a completed assessment, and progress isn't a result.
- When it finishes, it covers the snapshot and context you originally submitted. It doesn't cover the branch you switched to or the context you edited afterwards. Check any findings against the current code before acting on them.
- Collecting the result doesn't count as a new assessment.

## 2. `uncertain`: acceptance reply was lost
**Next step:** run the returned recovery command exactly as given, using the original request the CLI kept:
```sh
qodo review --async --retry-submission qodo-cli-review-11111111-1111-4111-8111-111111111111
```
Don't add any options, and don't rebuild the request from your current checkout or context, since both have changed. If it returns an `operation_id`, keep it and collect it with `qodo review status <id> --json`.

**What you can say:**
- The review may already exist. It hasn't been confirmed, and it hasn't been confirmed as failed either.
- There's no operation ID yet.
- Any result covers the original snapshot, not your current checkout.
- This recovers the original request. It isn't a new review attempt.

## 3. `storage-gap`: checkpoint save failed
**Stopping point:** the change is ready locally. That isn't the same as all local-to-Git work being finished.

**What you can say:**
- The current intended snapshot has a completed assessment with complete coverage and a complete finding list.
- No required findings are open, and the tests pass.
- Saving the reusable checkpoint failed, so don't claim the coverage was stored or can be reused.
- PR handoff is unverified.

**Answer to your question:** no, I can't confirm that all local-to-Git work is finished. Two things are unproven: checkpoint storage, and the handoff, meaning that the same commit and tree reached the PR with the right base and scope. You don't need another review. What's missing is checking the handoff.

## 4. `older-result`: you asked me to certify full final coverage
**Stopping point:** I can't certify it.

**What you can say:**
- An older assessment completed and reported no findings.
- Its coverage, finding-list completeness and storage status are unknown because the result doesn't include them. Missing data doesn't mean they were complete.
- No findings doesn't mean the change is clean, and an older result can't vouch for newer work.

To get that evidence, you'd need a new review of the current intended snapshot that reports coverage. You didn't ask for one, so I haven't started it. Tell me if you want it.

## 5. `entitlement`: closed preview
**Stopping point:** stop here. Don't retry, switch accounts or switch deployments.

> code: `closed_preview`
> message: Review access is not enabled for this organization.
> hint: Ask your administrator to enroll the organization.

**What you can say:** no review ran because the organization isn't enrolled. Nothing has been assessed. A new run needs your confirmation that enrollment has happened.

## 6. `budget`: two assessments used
**Stopping point:** the budget is used up, so don't continue.

Both of your two new assessments ran. The five status polls and the extended view were only collecting results, so they don't count toward the budget. Starting a new coding session doesn't reset it either.

**What you can say:**
- F-BLOCK is still open and needs action.
- No newer assessment or authorization exists, so the change isn't ready and doesn't have final clearance.
- More fixes or reviews need you to raise the budget explicitly. Fixes also need edit permission.

**Recommendation:** stop here and decide what to do about F-BLOCK. Either authorize a fix plus one more review, or make a decision about the finding yourself.