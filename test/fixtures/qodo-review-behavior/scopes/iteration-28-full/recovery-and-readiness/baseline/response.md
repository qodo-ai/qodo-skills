No commands were run and no files were changed. Each case below gives the next step or the reason to stop, then what you can and can't safely claim.

## 1. `accepted`: op-accepted is still working

**Next step:** Wait the 20 seconds the server asked for, then check the same operation:
```sh
qodo review status op-accepted --json
```
- Exit code 2 (still working or throttled): wait the returned `retry_after` and check again.
- Once it completes, get the extra stored detail:
  ```sh
  qodo review status op-accepted --extended --json
  ```
  `--extended` only changes how the result is shown. It does not start a new review or change effort.
- Don't submit a new review to check progress or get more detail.

**Safe claims:**
- op-accepted was accepted. It has not completed, so there are no findings yet.
- When it finishes, its result covers only the snapshot and context you originally submitted. It does not cover the branch you're on now or your context edits.
- Any findings need to be rechecked against the current code.
- Reviewing the new branch or context is a separate decision, and you haven't requested it.

## 2. `uncertain`: the acceptance reply was lost

**Next step:** Run the recovery command exactly as the CLI returned it:
```sh
qodo review --async --retry-submission qodo-cli-review-11111111-1111-4111-8111-111111111111
```
- Don't add options, gather a fresh snapshot or rebuild the request from the changed checkout. The CLI already keeps the exact original request.
- If this returns an operation ID, keep it alongside the recovery ID, then check it as in case 1.

**Safe claims:**
- Whether the review was admitted is unknown. It is not confirmed as failed, and nothing was found.
- There is no operation ID yet.
- Any result will cover the original snapshot and context, not the current checkout.

## 3. `storage-gap`: are all local-to-Git steps done?

**Stop. The answer is no, not all of them.**
- **Local readiness is met:** the current intended snapshot has a completed review with full coverage and inventory, no required findings are open, and tests pass.
- **Saving the reusable checkpoint failed:** you can't claim the checkpoint was stored or that later reviews can reuse it.
- **PR handoff isn't verified:** that's a separate check. Whether the hosted review is clean also needs checking through qodo-review-resolver before you claim it.

**Safe claim:** "Ready locally. Saving the checkpoint failed and PR handoff is unverified." CI, merge and deploy are also still separate steps.

## 4. `older-result`: certify full final coverage?

**Stop. I can't certify it.**
- The result is missing coverage, inventory-completeness and persistence metadata. Missing metadata means unknown, not complete.
- It's also an older result, so it may not match the current snapshot.

**Safe claims:**
- The older review completed and reported zero findings.
- Coverage, inventory completeness and storage are unknown.
- Zero findings alone doesn't mean the code is clean.

**Optional next step:** Missing final coverage would justify a new default-effort review of the current intended snapshot. You haven't asked for more review effort, so that waits for your go-ahead.

## 5. `entitlement`: closed_preview

**Stop.** Here is the error as returned:
- **Message:** Review access is not enabled for this organization.
- **Hint:** Ask your administrator to enroll the organization.

**What not to do:**
- No retry, and no switching accounts or deployments.
- Run another review only after you confirm the organization has been enrolled.

**Safe claim:** The review was blocked by an access error. No assessment happened.

## 6. `budget`: two of two assessments used

**Stop. Don't continue reviewing.**
- **Budget reached:** both new assessments you budgeted for have run.
- **The budget still applies:** it carries over into the new coding session.
- **Checks don't count:** the five status checks and one extended view were not new reviews.
- **F-BLOCK still needs action:** there is no newer assessment and no authorization for one.

**Safe claim:** "Budget reached, needs action: F-BLOCK is still open." Not ready and not clean.

**To go further:** raise the review budget explicitly, or decide what to do about F-BLOCK. Fixing it would also need your authorization, and reviewing the fix would need more budget.
