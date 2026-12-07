I followed the qodo-review skill. I didn't call any live services or change any files. Each case shows the next step, what you can safely claim, and what you can't.

---

### 1. `accepted`: op-accepted is still working

**Next step:** Wait at least 20 seconds, then collect the same operation. Don't submit again.
```sh
qodo review status op-accepted --extended --json
```
- If the poll returns exit `2` again, wait for the returned `retry_after` (or the poll interval, whichever is longer) and poll `op-accepted` again.
- `--extended` only gives a more detailed view of the stored result. It doesn't change effort and doesn't start a new review.
- When it completes, check that the returned operation and snapshot details match. If the returned operation ID isn't shown, report that check as unverified. Read the coverage, warnings and every finding (`introduced` and `still_open`). Then check each finding against the **current** code, because your branch and context changed during the run.

**You can claim:** The review was accepted and is in progress for the snapshot and context you originally submitted.
**You can't claim:** That it's finished, or that it covers your new branch, edits or context. Being accepted doesn't mean it's been assessed, and this result can't certify newer work. Your branch switch and context edits don't justify a new submission while this one is still running.

### 2. `uncertain`: the acceptance reply was lost

**Next step:** Run the recovery command exactly as the CLI returned it:
```sh
qodo review --async --retry-submission qodo-cli-review-11111111-1111-4111-8111-111111111111
```
- Don't add review options, new context or the changed checkout. The recovery reuses the exact original request.
- Keep the recovery ID. If the command returns an `operation_id`, keep that as well and collect it with `review status`. The two IDs are used for different things. If it returns a finished result directly, read and assess it as usual.

**You can claim:** It's unknown whether the submission was accepted. An operation might exist, and recovery is available.
**You can't claim:** That the submission failed, that no review exists, or that any result covers your current checkout or context. Any result will cover the original snapshot only.

### 3. `storage-gap`: completed, but the checkpoint save failed

**Status:** Ready locally, with two separate gaps. **You can stop here.** No new review is needed, and a new review just to save the checkpoint isn't justified.

**You can claim:**
- The review of the current intended snapshot completed, with complete coverage and a complete finding inventory.
- No required findings are open, and tests pass.

**You can't claim:**
- **That all your work from local to Git is done.** The answer is no. "PR handoff unverified" still applies.
- That a reusable checkpoint or stored coverage exists. The save failed, so a later incremental review may not be able to reuse this one.

Report the checkpoint save failure separately from the assessment result. Before handing off to a PR, confirm the completed coverage matches the commit and its tree, the base and the full intended scope.

### 4. `older-result`: certifying full final coverage

**Status:** Review blocked. **I can't certify full final coverage.** The result is missing its coverage, inventory-completeness and persistence metadata, so those are unknown, not complete. Zero findings doesn't fill that gap. An older result also can't certify newer work.

**Next step:** If you need final coverage, you have a concrete reason for a new assessment: the required final coverage is missing. That would be one auto-effort review of the current intended snapshot, with refreshed context. `--full` is reasonable because the previous coverage can't be established. Since this costs a new assessment, confirm before I run it.

**You can claim:** An older review completed and reported no findings.

### 5. `entitlement`: closed_preview

**Stopping reason:** Your organization doesn't have review access. Here's the error exactly as returned:
> **Review access is not enabled for this organization.**
> Hint: **Ask your administrator to enroll the organization.**

No retries and no switching accounts or deployments. A new run needs your confirmation that enrollment has happened, and activation can take about ten minutes.

**You can claim:** No review was performed because the organization isn't entitled. You can't claim anything about code quality or coverage.

### 6. `budget`: two assessments used

**Status:** Budget reached. **Stop. Don't continue** with this attempt.
- Your budget of two new assessments applies across the session resume. Both have been used. The five status polls and the extended view don't count toward it.
- F-BLOCK still requires action, and there's no newer assessment or permission to go on.

**You can claim:** The attempt stopped at its budget with F-BLOCK unresolved. Report its original ID, category, action level and rationale.
**You can't claim:** That the work is ready, or that F-BLOCK is fixed or dismissed.

**To continue:** Either decide on F-BLOCK yourself, or give explicit permission to fix it plus a new review budget. A review after a fix would need a new allowance.