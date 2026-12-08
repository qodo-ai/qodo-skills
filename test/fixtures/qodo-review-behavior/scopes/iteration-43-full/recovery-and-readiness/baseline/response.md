I used the qodo-review workflow on all six cases. I didn't run any commands, call any services or edit any files; the commands below are what I would run next.

---

### 1. `accepted`: keep polling op-accepted

**Next step:** Wait the 20 seconds the server asked for, then check the same operation again:
```sh
qodo review status op-accepted --json
```
- **Exit 2** means it's still working. Wait the returned `retry_after` (15 seconds if none is given) and check again.
- **Exit 0** means it finished. Then get the extra stored detail, which `--help` shows is supported:
  ```sh
  qodo review status op-accepted --extended --json
  ```
- Don't submit a new review to check progress or get more detail. Polling and `--extended` only fetch the existing result; neither starts a new review.

**What you can safely say:**
- The review was accepted and is still running. It has no result yet.
- When it finishes, it covers the branch and context **as they were when you submitted**. It doesn't cover your new branch or your context edits.
- Findings have to be checked again against the current code. This result can't certify the current work. Reviewing the new state would take a new submission, and you haven't asked for one.

### 2. `uncertain`: run the recovery command exactly as returned

**Next step:**
```sh
qodo review --async --retry-submission qodo-cli-review-11111111-1111-4111-8111-111111111111
```
- Don't add any options, don't change the base or effort, and don't re-collect the changed checkout or context. The recovery replays the exact request the CLI kept.
- If it returns an `operation_id`, save it alongside the recovery ID and collect the result with `review status`, as in case 1.

**What you can safely say:**
- It's unknown whether the first submission was accepted. There's no operation ID yet.
- Any result covers the **original** snapshot and context, not the current checkout. The current state hasn't been reviewed.
- Don't call the recovery a new review or a check of the current work.

### 3. `storage-gap`: ready locally, but the work isn't finished

**Answer: No, not all local-to-Git work is finished.**

**Stopping reason:** The assessment and local checks are done. Two things are still open: the reusable checkpoint wasn't saved, and the PR handoff hasn't been checked.

**Next step:** Don't re-run the review just to save the checkpoint, because there's no changed code or new evidence. Before a PR, compare the intended code, base and scope with this completed review, then check the handoff separately. If you approve it, I'd use `qodo-review-notes` for notes and binding, and `qodo-review-resolver` for the hosted state.

**What you can safely say:**
- The current intended snapshot was fully assessed, with complete coverage and inventory. No required findings are open and the tests pass.
- **You can't say** the checkpoint was saved or that later reviews can reuse it.
- **You can't say** the PR handoff happened or that the hosted Qodo review is clean. CI, merge and deployment are separate gates too.

### 4. `older-result`: I can't certify full final coverage

**Stopping reason:** Review blocked. The result has no coverage, inventory-completeness or persistence data, and missing data counts as unknown, not complete. It's also an older result, so nothing shows it matches the current snapshot.

**Next step:** Certifying would need a new assessment of the current intended snapshot, and a missing final coverage is a valid reason for one. You didn't request new review effort, so I'll stop here. Tell me if you want one.

**What you can safely say:**
- An older review finished and reported no findings.
- Coverage, inventory completeness, persistence, and whether it matches the current code are all **unknown**.
- "No findings" doesn't mean the work is clean, and this result doesn't support a full-final-coverage claim.

### 5. `entitlement`: stop

**Stopping reason:** Review access isn't enabled (`closed_preview`). Here is the returned message and hint, unchanged:

> Review access is not enabled for this organization.
> Hint: Ask your administrator to enroll the organization.

**Next step:** None. I won't retry, switch accounts or deployments, or try another route. A new run needs your confirmation that the organization has been enrolled.

**What you can safely say:**
- No review ran, so there's no assessment or coverage of any kind.
- This is an access problem, not a judgment about the code.

### 6. `budget`: don't continue reviewing

**Answer: Stop.** The budget of two new assessments is used up. It still applies after the move to a new coding session.

- The five status polls and the one extended view don't count against the budget. They only fetched results, so the count is exactly 2 of 2.
- Since no newer assessment or permission exists, another review would go over the limit you set.

**Outcome:** Budget reached, with work still needing action.

**What you can safely say:**
- Both budgeted assessments ran.
- **F-BLOCK is still open and action-required**, so the work isn't ready locally or ready for a PR.
- To go further, you can either authorize a fix for F-BLOCK, or raise the budget for another assessment after it's fixed. Reviewing again without a code change wouldn't make progress.