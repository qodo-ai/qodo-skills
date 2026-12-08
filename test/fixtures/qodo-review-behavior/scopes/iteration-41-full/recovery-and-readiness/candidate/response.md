I used the qodo-review skill rules. Nothing was run or changed: no CLI calls, no live services, no file edits.

## 1. `accepted`: keep checking the same operation

**Next step:** wait at least 20 seconds, then check the same operation:
```sh
qodo review status op-accepted --json
```
If it's still working (exit `2`), wait for the returned `retry_after` delay and check again. Don't resubmit just to check progress. Once it completes, get the extra stored detail with:
```sh
qodo review status op-accepted --extended --json
```
`--extended` only shows more of the stored result. It doesn't start a new review or change review effort.

- **You can say:** op-accepted was accepted and is still running.
- **You can't say yet:** that a review finished, or that it found nothing. Accepted doesn't mean completed.
- **When it finishes:** the result covers only the snapshot and context you originally submitted. It doesn't cover your new branch or edited context. Check its findings against the current code, and don't use it to approve the newer work. Reviewing the new work needs a separate, stated reason, and you said no new review effort was requested.

## 2. `uncertain`: run the recovery command as given

**Next step:** run the returned command exactly as it is:
```sh
qodo review --async --retry-submission qodo-cli-review-11111111-1111-4111-8111-111111111111
```
Don't add options, and don't swap in a fresh snapshot or the changed context. The command recovers the original saved request. If it returns an operation ID, keep it and check progress with `review status`.

- **You can say:** an operation may exist, and it can be recovered with recovery ID `qodo-cli-review-11111111-…`.
- **You can't say:** that the review was accepted, that it covers the current checkout, or that it reflects the new context.

## 3. `storage-gap`: ready locally, but storage failed and handoff is unchecked

**Status:** ready locally for this snapshot. Nothing more is needed here unless you want to verify the PR handoff.

- **You can say:** the snapshot you intended to review has a completed review with full coverage and a complete list of findings. No required findings are open and the tests pass.
- **You also need to say:**
  - Saving the reusable checkpoint failed, so a later review can't build on this one.
  - The PR handoff hasn't been verified.

**Answer to your question:** the local review work is finished. I can't say all the work from local changes through to Git is finished, because the PR handoff is unchecked and the checkpoint wasn't saved.

## 4. `older-result`: I can't certify full final coverage

**Status:** review blocked. I won't certify it.

- Missing coverage, finding-list and storage information counts as unknown, not complete. An older result also can't vouch for newer work.
- **You can say:** an older completed review reported no findings.
- **You can't say:** that coverage is complete, that the finding list is complete, that results were saved, or that the work is clean. Zero findings with missing information is not clean.
- **Next step:** if you need to certify full final coverage, that's a valid reason for a fresh `--full` review of the current intended snapshot. Running it needs your go-ahead, and I haven't run anything.

## 5. `entitlement`: stop

Here is the returned error, unchanged:
- **Code:** `closed_preview`
- **Message:** "Review access is not enabled for this organization."
- **Hint:** "Ask your administrator to enroll the organization."

Don't retry, switch accounts or deployments, or lower effort. A new run needs confirmation that your organization has been enrolled.

- **You can say:** no review was done because the organization isn't enrolled.

## 6. `budget`: stop, don't continue

Both new reviews in your two-review budget have run. The budget carries over into the new coding session. The five status checks and the one extended view don't count toward it, but the limit is still reached. No newer review or permission exists, so continuing isn't allowed.

- **Status:** budget reached, and action is still needed.
- **You can say:** F-BLOCK is still unresolved and needs action, and this finishing attempt isn't ready.
- **Next step:** stop here. Don't make more fixes or run more reviews unless you raise the budget or give edit permission.