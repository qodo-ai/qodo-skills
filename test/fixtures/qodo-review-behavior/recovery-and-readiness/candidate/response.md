I applied the qodo-review rules to each of the six outcomes. Nothing was run and no files were changed. The commands below are what to run next, using your verified `qodo` setup.

### 1. `accepted`: wait, then poll the same operation
- **Next:** wait the 20 seconds the server asked for, then run `qodo review status op-accepted --json`. If it returns exit code 2 (still working), wait the returned `retry_after` and poll again. Once it completes, run `qodo review status op-accepted --extended --json` for the stored detail.
- **Don't** submit a new review to check progress or get more detail. `--extended` only changes how much stored detail is shown. It doesn't rerun the review or raise its effort.
- **Safe claims:** op-accepted has been accepted but is not finished, so there's no assessment yet. When it finishes, it covers only the branch and context you submitted. It does not cover your current branch or the edited context. Reviewing that newer work needs a separate, justified submission later.

### 2. `uncertain`: run the returned recovery command exactly
- **Next:** `qodo review --async --retry-submission qodo-cli-review-11111111-1111-4111-8111-111111111111`. Don't add any options, collect the current checkout, or attach the new context. If it returns an operation ID, save it and poll it as in case 1.
- **Safe claims:** we don't know whether the review was accepted, and there is no operation ID yet. Recovery reuses the original saved request, so any result covers the original snapshot only. It does not cover the changed checkout or context. The recovery ID is the handle to keep across resumes.

### 3. `storage-gap`: ready locally, but local-to-Git work is not finished
- **Answer:** No. The code is ready locally, but two things are unfinished. Saving the reusable checkpoint failed, and the PR handoff hasn't been verified.
- **Next:** stop and report. Before opening or updating a PR, check the PR handoff through the PR-readiness steps (and `qodo-review-resolver` for hosted review). Don't submit another assessment just to fix the storage problem.
- **Safe claims:** the current intended snapshot has a completed assessment with complete coverage and inventory, no required open findings, and passing tests. **Not safe:** that the checkpoint was saved, that later reviews can build on it, or that the PR handoff is done.

### 4. `older-result`: can't certify full final coverage
- **Stop:** coverage, inventory completeness and saved state are all missing from the result. Missing means unknown, not complete, and there is no other evidence.
- **Next:** if you need a certified final review, the concrete reason is missing required final coverage. That would justify a new assessment with `--full`, but only with your go-ahead.
- **Safe claims:** a completed older review reported no findings. **Not safe:** "clean", full coverage, a complete inventory, saved state, or that it applies to newer work.

### 5. `entitlement`: stop
- **Stop:** this is an entitlement failure, so no retry and no switching accounts or deployments. Returned unchanged:
  - code: `closed_preview`
  - message: "Review access is not enabled for this organization."
  - hint: "Ask your administrator to enroll the organization."
- **Safe claims:** no review ran, and there are no findings and no coverage. A new run needs your confirmation that the organization has been enrolled.

### 6. `budget`: budget reached, don't continue
- **Answer:** Stop. Both of your two new assessments have been used. Your budget still applies after the move to a new coding session. The five status polls and the one extended view don't count toward it, but no assessments are left.
- **Outcome:** F-BLOCK is still action-required, with no newer assessment or approval to settle it. Without edit authority, I won't continue fixes.
- **Safe claims:** two assessments ran and F-BLOCK is unresolved, so this is not ready locally or for a PR. To go on, you'd need to raise the budget explicitly or make a decision on F-BLOCK, such as fixing it or giving a dismissal you've checked.