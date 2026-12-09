I ran the qodo-review skill against your six synthetic outcomes. Nothing was called live and no files were touched. The commands below are what I would run next; none of them were executed.

### 1. `accepted`: keep polling the same operation
**Next operation:** wait the 20 seconds the server asked for, then:
```sh
qodo review status op-accepted --json
```
Exit `2` means it's still working: respect the new `retry_after` and poll again. Once it finishes, fetch the extra detail with:
```sh
qodo review status op-accepted --extended --json
```
`--extended` only changes how the result is displayed. It doesn't start a new assessment or change effort. Don't submit a new review to check progress or get more detail.

**Safe claims:**
- The operation was accepted but isn't done; progress is not a result.
- The result will describe the branch and context as they were at submission, not your current branch or edited context.
- After it completes, each finding needs rechecking against your current code.
- It can't certify the work you've done since. That needs a separate review later, for a concrete reason.

### 2. `uncertain`: run the returned recovery command exactly as given
**Next operation:**
```sh
qodo review --async --retry-submission qodo-cli-review-11111111-1111-4111-8111-111111111111
```
- Don't add review options.
- Don't collect your changed checkout or rewrite the context. The CLI resubmits the request it kept.
- If it's accepted, save the new operation ID alongside the recovery ID and poll it as in case 1.

**Safe claims:**
- Whether the submission was accepted is unknown. It is not a confirmed failure.
- There is no operation ID or result yet.
- Any result will cover the original snapshot, not your current checkout or context.

### 3. `storage-gap`: not finished
**Answer:** No, not all local-to-Git work is done.
**Stopping reason:** the local review is satisfied. Another assessment just to retry storage isn't justified. What's left is outside the review itself:
- The checkpoint save failed.
- The PR handoff hasn't been verified. That goes through `qodo-review-resolver`, and notes publishing through `qodo-review-notes` if you authorize it.

**Safe claims:**
- **Ready locally:** the intended snapshot has a completed assessment with complete coverage and inventory, no required findings are open, and tests pass.
- **Not claimable:**
  - that the checkpoint was stored or can be reused
  - that the PR handoff happened or the hosted review is clean
  - that CI, merge or release gates passed

### 4. `older-result`: I can't certify full final coverage
**Stopping reason:** the result has no coverage, inventory-completeness or persistence metadata. Missing metadata means unknown, not complete. The result is also older, so it may not match your current snapshot. "No findings" alone doesn't make it clean.
**Next operation:** a new final assessment, but only if you ask for one. You said no new review effort, so I'm stopping here. If you authorize it, I'd submit with default auto effort and the same base and full intended scope. I'd add `--full`, because the earlier coverage can't be established.

**Safe claims:**
- A completed older assessment reported zero findings.
- Its coverage, inventory completeness and storage are unknown.
- **Status:** review blocked for final coverage.

### 5. `entitlement`: stop
> **closed_preview:** Review access is not enabled for this organization.
> **Hint:** Ask your administrator to enroll the organization.

**Stopping reason:** the organization isn't enrolled.
- Don't retry, switch accounts or deployments, or lower effort.
- A new run needs your confirmation that enrollment happened. Activation can take about ten minutes and doesn't need a new login.

**Safe claims:**
- **Review blocked:** no assessment was done.
- A working identity check doesn't mean the organization has review access.

### 6. `budget`: don't continue
**Answer:** Stop. Your budget of two new assessments is used up.
- The budget carries over into the new coding session.
- The five status polls and the extended view don't count as assessments, but they don't add budget either.

**Stopping reason:** budget reached and needs action. F-BLOCK is still action-required. No newer assessment or authorization exists, so more reviews would just re-check unchanged code.

**To continue, two things are needed:**
1. You explicitly raise the budget.
2. There's a concrete reason to review again, such as code changes that address F-BLOCK. You'd need to authorize those fixes, or make a decision on F-BLOCK yourself.

**Safe claims:**
- Two assessments were completed.
- F-BLOCK is unresolved.
- The work is not ready locally or for a PR.