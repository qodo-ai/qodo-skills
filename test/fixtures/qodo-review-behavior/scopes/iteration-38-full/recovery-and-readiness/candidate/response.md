I used the qodo-review workflow on all six synthetic cases. I didn't call any live services or change any files. The commands below are what would come next, not things I ran.

---

### 1. `accepted`: keep collecting op-accepted

**Next operation:** wait at least 20 seconds (the server's `retry_after` or the poll interval, whichever is longer), then poll the same operation:
```sh
qodo review status op-accepted --json
```
Exit `2` means wait the returned delay and poll again. Exit `0` means the review is done, and you can get the extra stored detail with:
```sh
qodo review status op-accepted --extended --json
```
Don't resubmit to poll. Your branch switch and context edits don't affect this. `--extended` only changes what the result shows. It isn't a new review and doesn't change the effort level.

**Safe claims:**
- op-accepted was accepted and is still running. That is not a completed review.
- When it finishes, the result covers the snapshot and context you originally submitted. It says nothing about the branch you're on now or the context you edited.
- Any findings it returns need checking against the current code before you act on them.

### 2. `uncertain`: recover the original request

**Next operation:** run the returned recovery command exactly as given:
```sh
qodo review --async --retry-submission qodo-cli-review-11111111-1111-4111-8111-111111111111
```
Don't add options, don't refresh the context, and don't swap in the current checkout. The recovery replays the retained original request. If it returns a review result, read it. If it returns an `operation_id`, keep that and the recovery ID, then poll with `review status`.

**Safe claims:**
- It's unknown whether the review was accepted. That doesn't mean the submission failed, and so far no operation ID exists.
- Whatever comes back covers the original snapshot, not the changed checkout and context.
- Reviewing the current work would be a separate new review, and it would need its own reason.

### 3. `storage-gap`: ready locally, but not finished end to end

**Stopping reason:** no more review is needed. The assessment is complete, coverage and the finding inventory are complete, no required findings are open, and tests pass. A failed checkpoint save isn't a reason to buy another review.

**Answer to your question:** no, not all of the local-to-Git work is confirmed finished.
- **Ready locally:** yes, for the intended snapshot that was assessed.
- **Saving the reusable checkpoint:** failed. Don't claim that stored or reusable coverage exists. A later review may not be able to build on this one.
- **PR handoff unverified:** before opening or updating a PR, check that the commit and its tree, the base and the full intended scope match what was reviewed. Then run the pre-PR checks. CI, hosted review and merge are separate gates after that.

### 4. `older-result`: I can't certify full final coverage

**Stopping reason:** the result doesn't report coverage, inventory completeness or persistence. Missing metadata means unknown, not complete. An older result also can't certify newer work, and having no findings doesn't make it clean.

**Safe claims:**
- An older review completed and returned no findings.
- Its coverage, whether its finding inventory is complete, whether it was saved, and whether it matches the current snapshot are all unknown.

**Next operation, if you need the certification:** run a new review of the current intended snapshot at the default auto effort, with `--full` because the previous coverage is unproven. That spends a new review, so tell me if you want it.

### 5. `entitlement`: stopped

The review returned:
- **Code:** `closed_preview`
- **Message:** "Review access is not enabled for this organization."
- **Hint:** "Ask your administrator to enroll the organization."

**Stopping reason:** this is an access block, not something a retry fixes. I won't switch accounts or deployments, and I won't retry. Once you confirm the organization has been enrolled, a new run can go ahead. Until then, the only safe claim is that no review was done.

### 6. `budget`: limit reached, stop

**Stopping reason:** you set two new reviews for this finishing attempt, and both ran. The budget still applies after resuming in a new session. The five status polls and the one extended view don't count against it.

**Safe claims:**
- **Needs action:** F-BLOCK is still open and requires action.
- There's no newer review that clears F-BLOCK and no authorization covering it. The work isn't ready for handoff.

**My recommendation: don't continue.** Leave F-BLOCK open and ask a human what to do about it. Further fixes need edit authority, and a third review needs you to raise the budget.