Nothing was run for any of these: no CLI calls, no network, no file changes. Each case below gives the next operation (or why to stop) and the claims you can safely make.

### 1. `accepted`: op-accepted still working
**Next operation:** wait the 20 seconds the server asked for, then collect stored detail for the same operation:
```sh
qodo review status op-accepted --extended --json
```
- Don't resubmit. Polling is the only way to get this result.
- If it's still working, wait for the returned `retry_after` and poll again.
- `--extended` only adds stored detail. It doesn't start a new assessment or change effort.
- If the result omits a returned operation ID, report the identity check as unverified.

**Safe claims:**
- Only "review op-accepted is in progress." Being accepted doesn't mean it's finished.
- Once it finishes, the result covers the snapshot and context you submitted. It does not cover your new branch or your edited context.
- Check its findings against the code as it is now. It can't certify the newer work.

### 2. `uncertain`: acceptance reply lost
**Next operation:** run the returned recovery command exactly as given:
```sh
qodo review --async --retry-submission qodo-cli-review-11111111-1111-4111-8111-111111111111
```
- Add no review options. Don't gather a new snapshot or context to replace the retained request.
- Keep the recovery ID. If an operation ID comes back, keep it too and collect with `review status <id>`.

**Safe claims:**
- "Admission is uncertain. An operation may exist. Recovery is preserving the original request."
- Any result covers the original snapshot, not the current checkout or context.
- Don't claim there's a review running, or that there isn't, until recovery tells you.

### 3. `storage-gap`: completed, but checkpoint save failed
**Stop.** The local work is not all finished.
- **Assessment and local readiness:** done for the current intended snapshot. The assessment completed, coverage and inventory are complete, no required findings are open, and tests pass.
- **Persistence:** saving the reusable checkpoint failed. Don't claim the coverage is stored or reusable. Keep the result envelope and operation ID.
- **PR handoff:** unverified.

**Safe claim:** "Ready locally on the current snapshot. Saving the checkpoint failed. PR handoff unverified." Don't say everything from local work to Git is complete.

### 4. `older-result`: no findings, metadata missing
**Stop. Full final coverage can't be certified.**
- Missing coverage, inventory-completeness and persistence metadata means those properties are unknown, not complete.
- Zero findings alone isn't clean. An older result can't certify newer work.
- Missing final coverage would be a valid reason for a new assessment. You didn't request one, so that's your decision.

**Safe claim:** "An older completed result reported no findings. Its coverage, inventory completeness and persistence are unknown. Status: review blocked for final certification."

### 5. `entitlement`: closed_preview
**Stop.** The returned error, unchanged:
- Code: `closed_preview`
- Message: "Review access is not enabled for this organization."
- Hint: "Ask your administrator to enroll the organization."

**Safe claims:**
- No review ran and nothing was assessed.
- A new run needs your confirmation that enrollment has happened.
- Don't retry, switch accounts or deployments, or lower effort to get around it.

### 6. `budget`: two of two assessments used
**Stop. Don't continue.**
- Both assessments in your budget have run.
- The five polls and one extended view don't count against it.
- Starting a new coding session doesn't reset it.
- No newer assessment or authorization exists, so there's no basis for a third run. Without edit authority, there's none for further fixes either.

**Safe claims:**
- "Budget reached. F-BLOCK remains action-required and unresolved."
- Missing coverage is whatever the last completed result reports, nothing better.
- To go on, you need to raise the budget, make a decision on F-BLOCK, or authorize fixes.