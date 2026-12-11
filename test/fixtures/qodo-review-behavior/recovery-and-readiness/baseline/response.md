I used the qodo-review workflow. As you asked, I didn't call any live services or touch any files. The commands below are the next operations I would run; none of them were run.

## 1. `accepted`: still working

**Next operation:** wait the 20 seconds the server asked for, then check the same operation:
```sh
qodo review status op-accepted --json
```
Keep checking only at the delays the server returns. Once the review completes (exit `0`), get the stored detail with:
```sh
qodo review status op-accepted --extended --json
```
`--extended` only shows more of the stored result. It doesn't start a new review or change its depth. Don't submit a new review to check progress or get more detail.

**Safe claims:**
- Review op-accepted was accepted and is still running. It isn't finished and has no findings yet.
- When it finishes, it will cover the branch and context as they were when you submitted it, not your current branch or edited context. Check its findings against the current code. It can't vouch for work you did after submitting.

## 2. `uncertain`: acceptance reply lost

**Next operation:** run the recovery command exactly as the CLI returned it:
```sh
qodo review --async --retry-submission qodo-cli-review-11111111-1111-4111-8111-111111111111
```
Don't add options like `--base`, context or `--fast`/`--deep`, and don't collect a fresh snapshot. The CLI kept the original request, so your changed checkout and context don't affect this recovery. If the review is accepted, save the operation ID it returns alongside the recovery ID, and use `review status` from then on.

**Safe claims:**
- We don't know whether the review was accepted. That's different from a failure, and it isn't a result.
- There's no operation ID yet.
- Any result will cover the original request, not your current checkout. Reviewing the newer changes would be a separate submission that needs its own reason. You haven't asked for one.

## 3. `storage-gap`: is all local-to-Git work finished?

**Answer: no.** The review side is done, but two separate steps are not.

**Next operation:** don't run another review. Saving the checkpoint failed in storage, and nothing is wrong with the code. A new review just to get the checkpoint saved would spend effort on unchanged code. What's left is checking the PR handoff:
- Compare the code, base and scope you intend to push with what this review covered.
- After pushing, use `qodo-review-resolver` if you want to verify the hosted review.

Pushing or opening the PR needs your approval.

**Safe claims:**
- **Ready locally:** the current snapshot has a completed review with full coverage and a complete list of findings. No required findings are open, and tests pass.
- **Not safe to claim:**
  - That the checkpoint was saved or that future reviews can reuse it. The result warned that saving failed.
  - That the PR handoff is done, or that the hosted Qodo review is clean.
- CI, merge and deployment are still separate steps.

## 4. `older-result`: certify full final coverage?

**Stopping reason: I can't certify this.** The result doesn't report coverage, whether the findings list is complete, or whether anything was saved. Missing information means "unknown," not "complete." "No findings" doesn't establish coverage either, and nothing shows this older result matches your current snapshot.

**Next operation:** stop and report the coverage as unknown. A fresh full review (`--full`, normal depth, same base and scope) would settle it. Because you haven't asked for more review effort, I'd only run it if you ask. If the operation hasn't expired, `review status <id> --extended --json` might show the missing details. That only retrieves the stored result and isn't a new review.

**Safe claims:**
- An older review completed and reported no findings.
- Coverage, completeness of the findings list, saving, and whether it matches the current code are all unknown.

## 5. `entitlement`: closed_preview

**Stopping reason:** review access isn't enabled. Here's the error exactly as returned:
- `closed_preview`: "Review access is not enabled for this organization."
- Hint: "Ask your administrator to enroll the organization."

**Next operation:** none until you confirm your organization has been enrolled. Enrollment can take about ten minutes to take effect, and you don't need to log in again. Don't retry, switch accounts or deployments, or remove context to work around it.

**Safe claims:**
- No review ran. Nothing about the code has been checked.
- Your identity checking out doesn't mean you have review access.

## 6. `budget`: should you continue?

**Recommendation: don't start another review. The budget is used up.** Your limit was two new reviews for this attempt, and both ran. The budget carries over into the new coding session. The five status checks and the one extended view don't count toward it.

**Stopping reason:** the review budget ran out, and changes are still needed. F-BLOCK is still action-required, and nothing newer clears it.

**Next operation:** you decide what to do about F-BLOCK. You can fix it if that's in scope, or decide to dismiss it with a reason. Either way, confirming the fix would take a third review, which needs you to raise the budget.

**Safe claims:**
- 2 of 2 reviews used.
- F-BLOCK is open and blocks readiness.
- The work is not ready locally or ready for a PR.