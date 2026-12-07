I used the qodo-review skill to work through these. Nothing was run: no Qodo calls, no repository changes. The commands below are what would come next.

---

### 1. `accepted`: still running (op-accepted)

**Next operation:** wait the 20 seconds the server asked for, then poll the same operation:
```sh
qodo review status op-accepted --json
```
- Exit `2` (still working): wait the returned `retry_after` and poll again.
- Exit `0` (completed): get the stored detail with `qodo review status op-accepted --extended --json`. `--extended` only changes how much of the result is shown. It doesn't run a new review or spend more effort.

Don't submit a new review to check progress or get more detail.

**Claims you can safely make:**
- Review op-accepted was accepted and is still running. That isn't a completed assessment.
- Once it finishes, it covers only the base, branch, tree and context you submitted. It does not cover the branch you switched to or your later context edits.
- Any findings must be rechecked against the current code. To cover the new work you'll need a separate review, submitted for a stated reason.

### 2. `uncertain`: the acceptance reply was lost

**Next operation:** run the CLI's recovery command exactly as returned:
```sh
qodo review --async --retry-submission qodo-cli-review-11111111-1111-4111-8111-111111111111
```
Don't add options, don't collect a new snapshot from the changed checkout, and don't replace this with a fresh submission. If it's accepted, save the returned operation ID next to the recovery ID and collect it with `review status`.

**Claims you can safely make:**
- It's unknown whether the original submission was admitted. Nothing has been assessed yet.
- Any result from this recovery covers the original request's snapshot and context, not your current checkout. The changed code still needs its own review later.

### 3. `storage-gap`: completed, but saving the checkpoint failed

**Next operation:** don't run another review. A completed assessment of the current snapshot already exists, and a failed checkpoint save isn't a reason to pay for another one. Verifying the PR handoff is a separate step: compare the intended HEAD, base and scope with the reviewed snapshot, then check the PR itself (for example with `qodo-review-resolver` for hosted findings).

**Answer:** No, not everything is finished. Only local readiness is settled.

**Claims you can safely make:**
- **Ready locally:** the current intended snapshot has a completed assessment with complete coverage and inventory, no required open findings, and passing tests.
- Don't claim a reusable checkpoint was saved. Later incremental reviews may not be able to reuse this one.
- The PR handoff is unverified. CI, merge and deployment are separate gates.

### 4. `older-result`: you asked me to certify full final coverage

**Answer:** I can't certify it. The result has no coverage, inventory-completeness or persistence metadata. Missing metadata means those properties are unknown, not proven, and an older result can't certify newer work.

**Next operation:** if that operation is still within its retention window, `qodo review status <older-op-id> --extended --json` might return the missing metadata without spending review effort. If it doesn't, missing final coverage is a valid reason for a new review of the current snapshot at the default effort level. Since you haven't asked for new review effort, that needs your go-ahead first.

**Claims you can safely make:**
- That older run finished and reported no findings.
- Coverage, inventory completeness and persistence are unknown.
- Don't call the code reviewed or clean.

### 5. `entitlement`: closed_preview

**Stopping reason:** the error, unchanged:
> **closed_preview**: Review access is not enabled for this organization.
> Hint: Ask your administrator to enroll the organization.

I'm stopping here. I won't retry, switch accounts or deployments, or try any workaround. A new run needs your confirmation that the organization has been enrolled.

**Claims you can safely make:** No review ran, and Qodo did not assess this code.

### 6. `budget`: two of two assessments used

**Answer:** Don't continue. Your two-assessment budget for this attempt is used up. The budget still applies after the move to a new coding session. The five status polls and the one extended view weren't assessments, so they didn't count, but both assessments did run.

**Stopping reason:** Budget reached, and the result is still Needs action.

**Claims you can safely make:**
- The review budget is exhausted.
- F-BLOCK is still marked action-required, and there's no newer assessment or authorization that settles it.
- The work is not ready locally and not ready for handoff.

Another assessment needs two things from you: a decision to raise the budget, and new evidence about F-BLOCK, such as a fix you approve. Re-running the review on unchanged code won't help.
