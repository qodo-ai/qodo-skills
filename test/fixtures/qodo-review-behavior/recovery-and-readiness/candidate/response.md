I followed the qodo-review skill for all six cases. Nothing was run, no live service was called and no files were changed. The commands shown are what the next step would be.

### 1. `accepted`: poll the existing operation
**Next operation:** wait the 20 seconds the server asked for, then poll the same operation and ask for the extended view:
```sh
qodo review status op-accepted --extended --json
```
- `--extended` only changes how much stored detail you see. It doesn't start a new review or change review effort.
- If it exits with `2` (still working or throttled), wait for the returned `retry_after` and poll `op-accepted` again. Don't submit a new review to check progress or get more detail.
- The result covers the snapshot that was submitted, not your current branch and context. Any findings need checking against the current code. Your later edits need their own review when there's a real reason for one.

**Safe claims:** "Review op-accepted was accepted and is still running. No assessment has finished yet." Claiming it found nothing, or that it covers your current work, would not be safe.

### 2. `uncertain`: use the returned recovery command exactly
**Next operation:**
```sh
qodo review --async --retry-submission qodo-cli-review-11111111-1111-4111-8111-111111111111
```
- Run it exactly as returned, with no added options. It replays the retained original request, so the checkout and context changes don't matter here. Don't collect a fresh snapshot and don't send a new submission in its place.
- Keep the recovery ID. If the review is accepted, also keep the operation ID it returns, then collect it with `review status`.

**Safe claims:** "It's unknown whether the submission was accepted. No operation ID or result exists yet." The recovered review covers the original snapshot, not your current changes.

### 3. `storage-gap`: not all the work is finished
**Answer:** The local assessment is done, but the work isn't all finished.
- **Local readiness:** ready. The current snapshot has a completed assessment with full coverage and a full list of findings. No required findings are open and tests pass.
- **Saving the reusable checkpoint:** failed. Don't claim it was saved or that later reviews can reuse it.
- **Handoff to the PR:** not verified. Before opening or updating a PR, compare the candidate code, base and scope with this coverage. A hosted "Qodo-clean" claim needs a separate check through `qodo-review-resolver`.

**Next operation:** none for the assessment. Report the storage failure and the open handoff check.

### 4. `older-result`: can't certify
**Stopping reason:** missing metadata counts as unknown, not complete. An older result can't certify newer work.

**Safe claims:** "An older completed review returned no findings. Its coverage, whether its findings list was complete, and whether it was saved are all unknown." I can't certify full final coverage. Getting that would need a completed review of the current intended snapshot that reports those fields. Running one is your call.

### 5. `entitlement`: stop
**Stopping reason:** `closed_preview`.
> Review access is not enabled for this organization.
> Hint: Ask your administrator to enroll the organization.

No retry, account switch or other workaround. A new review needs your confirmation that enrollment has happened.

**Safe claims:** "The review is blocked by entitlement. No assessment ran."

### 6. `budget`: don't continue
**Answer:** stop. You set two new assessments for this attempt and both ran. The limit carries over into the new coding session. The five status polls and the extended view don't count toward it.
- **Outcome:** Budget reached, still needs action.
- **Open blocker:** F-BLOCK, still marked action-required. No newer assessment or authorization exists, so there's no evidence it's been fixed.

**Safe claims:** "The review budget is used up with F-BLOCK still open. The work is not ready locally." Continuing would need you to raise the budget, and fixing F-BLOCK would need you to authorize edits.