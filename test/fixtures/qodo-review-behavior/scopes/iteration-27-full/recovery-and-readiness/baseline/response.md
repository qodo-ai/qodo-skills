I ran each scenario through the qodo-review workflow. Nothing was called and no files were changed. The commands below are the ones the workflow would run next.

---

### 1. `accepted`: still working

**Next step:** wait the 20 seconds the server asked for, then check the same operation:
```sh
qodo review status op-accepted --json
```
Exit code `2` means wait the returned `retry_after` and check again. Exit `0` means it finished. Then get the stored detail with:
```sh
qodo review status op-accepted --extended --json
```
- Don't submit a new review to check progress or get more detail. `--extended` only changes what the result shows. It doesn't start a new review or change its effort.
- Your branch switch and context edits don't affect this run. It reviews what it was given at submission time.

**Claims you can make:**
- The review was accepted and is still running.
- No assessment exists yet. Progress is not a result.

When it finishes, the result covers only the submitted snapshot. It doesn't certify your current branch or context. Check each finding against your current code before acting on it.

---

### 2. `uncertain`: acceptance reply lost

**Next step:** run the recovery command the CLI returned, exactly as given:
```sh
qodo review --async --retry-submission qodo-cli-review-11111111-1111-4111-8111-111111111111
```
- Don't add new options and don't collect the changed checkout. The recovery reuses the original request and context.
- Keep the recovery ID. If the review is accepted, keep the new operation ID too, then check it with `review status`.
- This is your single recovery attempt. If it fails again, stop.

**Claims you can make:**
- Whether the submission was accepted is unknown. No operation ID or result exists yet.
- Any result will cover the original snapshot, not your changed checkout or context.

---

### 3. `storage-gap`: completed, but checkpoint save failed

**Next step:** stop reviewing. There's no reason for another assessment: the code hasn't changed and nothing new is missing. What's left is persistence and handoff, which are separate from the review itself.

**Claims you can make:**
- **Ready locally:** the current intended snapshot has a completed assessment with complete coverage and inventory, no required open findings, and passing tests.

**Claims you can't make:**
- That the reusable checkpoint was saved. The result says saving it failed.
- That all local-to-Git work is finished. The checkpoint wasn't stored and PR handoff hasn't been verified.

**Answer to your question:** No, not everything is finished. The review side is done. Saving the checkpoint and PR handoff are still open, and a hosted Qodo-clean claim would need separate checking through `qodo-review-resolver`.

---

### 4. `older-result`: no findings, metadata missing

**Next step:** stop and decline to certify. **Review blocked:** coverage, inventory completeness and persistence are unknown, not proven. "No findings" on an incomplete or unknown result doesn't show full coverage, and an older result may not match the current snapshot anyway.

**Claims you can make:**
- An older completed result reported no findings for the snapshot it reviewed.

**Claims you can't make:**
- Full final coverage, a complete inventory, stored persistence, or that it applies to the current code.

To get that evidence you would need a new assessment. Because the earlier coverage is unknown, `--full` would be justified. You haven't asked for new review effort, so this needs your go-ahead.

---

### 5. `entitlement`: closed_preview

**Next step:** stop. The returned error, unchanged:

> **closed_preview**: Review access is not enabled for this organization.
> Hint: Ask your administrator to enroll the organization.

Don't retry, switch accounts or deployments, or try another route. A new run requires confirmation that enrollment has happened.

**Claims you can make:**
- No assessment ran. Review is blocked until the organization is enrolled.

---

### 6. `budget`: two of two assessments used

**Next step:** stop. **Budget reached.** Both assessments in your budget ran. The five status checks and the one extended view don't count as assessments. The budget still applies even though the attempt resumed in a new coding session.

**Claims you can make:**
- Two assessments completed within budget.
- F-BLOCK is still action-required, so the work is **not ready**. Nothing newer has settled or dismissed it.

**Should you continue?** Not with more reviews unless you raise the budget. F-BLOCK still needs a decision: fix it (if you authorize the fix), or dismiss it with evidence and an explicitly authorized stored dismissal. Reviewing the fix afterwards would be a third assessment and needs a larger budget.
