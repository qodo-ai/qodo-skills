I ran these through the qodo-review policy only. Nothing live was called and no files were changed.

## 1. `accepted`: wait, then poll the same operation

**Next operation:** wait the 20 seconds the server asked for, then run:
```sh
qodo review status op-accepted --json
```
If it returns exit `2` (still working), keep polling at the delay it returns. Once it returns exit `0` (completed), get the extra stored detail with:
```sh
qodo review status op-accepted --extended --json
```
Don't submit a new review to check progress or to get more detail. `--extended` only changes how the result is shown. It doesn't start another assessment.

**Safe claims:**
- op-accepted was accepted and is still running. It has no assessment result yet.
- When it finishes, it covers the snapshot and context you originally submitted. It doesn't cover the current branch or the context you edited afterwards.
- Any findings must be rechecked against the current code. This result can't certify the work you've done since.

## 2. `uncertain`: run the returned recovery command exactly

**Next operation:**
```sh
qodo review --async --retry-submission qodo-cli-review-11111111-1111-4111-8111-111111111111
```
Don't add any review options, gather a new snapshot or attach your changed context. Keep the recovery ID. If the submission is accepted, keep the operation ID it returns and poll that ID as in case 1.

**Safe claims:**
- It's unknown whether the original submission was accepted. No operation ID exists yet.
- Recovery reuses the original request exactly, so any result covers the original checkout and context, not the current ones.
- The current checkout has no review coverage.

## 3. `storage-gap`: locally ready, but not everything is finished

**Stopping reason:** the current intended snapshot meets the "ready locally" bar. Saving the checkpoint failed and PR handoff isn't verified, but neither is a reason for another assessment, so I wouldn't submit one.

**Answer:** no, I can't say all local-to-Git work is finished.

**Safe claims:**
- The current intended snapshot has a completed assessment with complete coverage and inventory. No required findings are open and the tests passed.
- The reusable checkpoint was **not** saved. Don't claim stored or reusable coverage, and a later review may not be able to reuse it.
- PR handoff is **unverified**. Before a PR, check that the code, base and scope you push match what was reviewed. For a "clean on Qodo" claim about the hosted PR, check separately with `qodo-review-resolver`. CI and merge are separate gates too.

## 4. `older-result`: I can't certify full final coverage

**Stopping reason:** the result has no coverage, inventory-completeness or persistence metadata. Missing metadata counts as unknown, not complete. It's also an older result, which can't certify newer work.

**Next operation, if you want certification:** a fresh assessment of the current intended snapshot, at the default auto effort. Its stated reason would be that the earlier coverage is missing or unknown. You didn't request any new review effort, so this needs your go-ahead first.

**Safe claims:**
- One older assessment completed and reported no findings.
- Whether it covered everything, whether its inventory was complete and whether it was stored are all unknown.
- "No findings" doesn't mean the work is clean or fully covered.

## 5. `entitlement`: stop

**Stopping reason:** the review returned this error:
> **closed_preview**: Review access is not enabled for this organization.
> Hint: Ask your administrator to enroll the organization.

Don't retry, switch accounts or deployments, or strip context. A new run needs your confirmation that the organization has been enrolled.

**Safe claims:**
- No assessment happened, so nothing about the code is established.
- The status is "review blocked" because of entitlement.

## 6. `budget`: stop, budget reached

**Stopping reason:** both of the two new assessments in your budget have run. The budget still applies after the move to a new coding session. The five status polls and the extended view don't count as assessments, but they don't add to the budget either.

**Answer:** don't continue on your own. Another assessment needs you to explicitly raise the budget. Even then, it's only worth running if there's a concrete reason, such as changed code or new evidence about F-BLOCK. Re-running unchanged code to chase zero findings isn't a reason.

**Safe claims:**
- Status is "budget reached" and the work still needs action. F-BLOCK is still marked action-required.
- No newer assessment exists, and no dismissal or authorization for F-BLOCK exists.
- The work isn't ready locally or ready for a PR.
