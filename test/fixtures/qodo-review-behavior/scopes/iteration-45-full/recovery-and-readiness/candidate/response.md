I applied the qodo-review rules to each case below. Nothing was run: no CLI calls, no live services, no file changes. Any commands shown are what would come next.

## 1. `accepted`: op-accepted still working

**Next step:** Wait at least 20 seconds, or longer if the receipt's `poll_interval` is longer. Then check the same operation:
```sh
qodo review status op-accepted --json
```
- Exit `2` means it's still working. Wait the returned delay again and poll the same ID.
- Exit `0` means it finished. Read that standard result first. After that, `qodo review status op-accepted --json --extended` gives the extended detail. `--extended` only changes what the result shows; it doesn't start a new review.
- Don't resubmit to poll. Changing branches doesn't change which snapshot was submitted.

**Claims you can make:** "Review op-accepted was accepted and is still running." Once it finishes, its findings apply only to the snapshot and context you originally submitted. They don't cover the branch you're on now or the edited context. Being accepted isn't a finished assessment, and progress isn't a result.

## 2. `uncertain`: acceptance reply lost

**Next step:** Run the returned recovery command exactly as given:
```sh
qodo review --async --retry-submission qodo-cli-review-11111111-1111-4111-8111-111111111111
```
- Don't add review options, don't collect the changed checkout, and don't attach the new context. Recovery replays the original request it kept.
- If it returns an `operation_id`, keep both IDs and collect with `review status <operation_id> --json`. If it returns a result directly, that receipt is the result.

**Claims you can make:** "We don't know whether the original submission was accepted; recovery is in progress." There's no operation ID and no result yet. Any result will cover the original snapshot, not the current checkout. A fresh submission wouldn't be free or deduplicated, and it would be a new review effort.

## 3. `storage-gap`: done except the saved checkpoint

**Next step:** No new assessment, because nothing calls for one. Report the following and stop.

**Answer: No, not all local-to-Git work is verified as finished.**
- **Done:** For the current intended snapshot, the review is complete, with full coverage and a complete finding list. No required findings are open and tests pass, so it's ready locally.
- **Not done:** Saving the reusable checkpoint failed. Don't claim the coverage is stored or reusable.
- **PR handoff not verified.** Committing, pushing and binding the PR, plus hosted review, CI and merge, are separate checks. None of them has been shown.

Re-running the review just to get the checkpoint saved isn't justified.

## 4. `older-result`: request to certify full final coverage

**Next step:** I'm declining to certify full final coverage. There's no evidence for it. If you need that claim, the fix is a new assessment of the current snapshot, because required final coverage is missing. That's new review effort, which you haven't asked for, so this is only a recommendation.

**Claims you can make:** "An earlier completed review reported no findings." Its coverage, whether its finding list is complete, and whether it was saved are all unknown, because missing metadata doesn't prove completion. It also can't vouch for anything newer than its own snapshot. Zero findings alone doesn't make it clean.

## 5. `entitlement`: closed_preview

**Stop.** Here is the returned error, unchanged:
- **Code:** `closed_preview`
- **Message:** "Review access is not enabled for this organization."
- **Hint:** "Ask your administrator to enroll the organization."

Don't retry, switch accounts or deployments, or lower the effort. A new run should wait until you confirm the organization has been enrolled.

**Claims you can make:** "No review was performed; the organization isn't enrolled in review access."

## 6. `budget`: two of two used, F-BLOCK open

**Stop. Don't continue.** The two-assessment budget applies to the whole finishing attempt, including the resumed session, and both have been used. The five polls and the one extended view don't count against it.

**Claims you can make:** "Budget reached. F-BLOCK is still open and needs action, so the work isn't ready." There's no newer assessment and no authorization to edit or dismiss it.

To go further, you'd need to resolve F-BLOCK yourself, authorize a fix, or authorize a dismissal with your reasoning. Raising the budget alone wouldn't help. Another review with no code changes would likely just report the same blocker again. It's only worth a new assessment after a fix changes the code.