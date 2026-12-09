I worked through these from the qodo-review skill rules only. I didn't run any command, call any service or touch any files. The commands below are what would run next.

## 1. `accepted` — wait, then check the same operation

**Next step:** wait 20 seconds as the server asked, then check the existing operation:
```sh
qodo review status op-accepted --json
```
- If it's still working (exit 2), wait for the returned `retry_after` and check again.
- Once it has completed (exit 0), get the extra stored detail with:
  ```sh
  qodo review status op-accepted --extended --json
  ```
  `--extended` only shows more of the stored result. It doesn't start a new review or add effort.
- Don't submit a new review to see progress or get more detail.

**Safe to say:** op-accepted has been accepted but hasn't finished. When it finishes, it covers the base, scope and context you originally submitted. It doesn't cover your new branch or the context you edited since. Any finding has to be rechecked against your current code before you act on it. Reviewing the new work would need its own reason and its own submission.

## 2. `uncertain` — run the returned recovery command exactly

**Next step:**
```sh
qodo review --async --retry-submission qodo-cli-review-11111111-1111-4111-8111-111111111111
```
Don't add any review options, and don't collect the changed checkout or context. The retry has to resend the request the CLI kept. If it's accepted, save the new operation ID alongside the recovery ID and check its status as in case 1.

**Safe to say:** it's unknown whether the review was accepted, and there's no operation ID yet. If the recovery succeeds, the result covers the original submitted snapshot, not your current checkout. Nothing has been reviewed yet.

## 3. `storage-gap` — no, not all local-to-Git work is finished

**Stopping reason:** the review part is done. The checkpoint save failed and the PR handoff hasn't been verified. Don't resubmit just to fix the save failure.

**Safe to say:**
- **Ready locally:** the current intended snapshot has a completed assessment, complete coverage and inventory, no required open findings, and passing tests.
- **Not safe to say:** that the reusable checkpoint was saved (it wasn't), that later reviews can reuse this coverage, or that the PR handoff is verified.

Before a PR, the remaining steps are separate:
- Publish notes and bind the PR with `qodo-review-notes`, if you authorize it.
- Verify the hosted review through `qodo-review-resolver`.
- CI and merge are their own checks.

## 4. `older-result` — I can't certify full final coverage

**Stopping reason:** review blocked by missing evidence. The result has no coverage, inventory-completeness or persistence data, so those are unknown, not proven. Having no findings doesn't fill that gap. It's also an older result, so it can't certify newer work.

**Next step, only if you ask for it:** a fresh assessment of the current intended scope using the same base and the default effort. `--full` is justified here because the previous assessment's completeness isn't established. You didn't request new review effort, so I won't submit one without your go-ahead.

**Safe to say:** "An older completed review reported no findings. Its coverage, inventory completeness and persistence are unknown." Don't call it clean or say it covers the final change.

## 5. `entitlement` — stop

The service returned this, unchanged:
- **Code:** `closed_preview`
- **Message:** Review access is not enabled for this organization.
- **Hint:** Ask your administrator to enroll the organization.

No retry, account switch or deployment change. A new run needs your confirmation that enrollment has happened.

**Safe to say:** the review was blocked by entitlement and no assessment took place.

## 6. `budget` — don't continue

**Stopping reason:** budget reached. You set two new assessments for this attempt and both have run. The budget still applies after resuming in a new session. The five status checks and the one extended view don't count against it.

**Outcome:** needs action. F-BLOCK is still action-required, and there's no newer assessment or authorization.

**Safe to say:** the review budget is used up, F-BLOCK is open, and the change isn't ready locally.

To go further, you'd need to do one of these:
- Raise the budget explicitly.
- Authorize a fix for F-BLOCK. Any new review after the fix would still need budget.
- Make a human decision about F-BLOCK.