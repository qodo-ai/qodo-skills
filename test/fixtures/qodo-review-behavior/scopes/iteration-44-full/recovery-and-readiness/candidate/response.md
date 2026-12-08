I handled all six cases with the qodo-review skill. Nothing was run: no live services were called and no files were changed. Each operation below is what the skill says to do next.

---

### 1. `accepted`: op-accepted is still working

**Next operation:** wait at least 20 seconds, as the server asked, then poll the same operation. Don't resubmit.
```sh
qodo review status op-accepted --json
```
- Exit code `2` means it's still working: wait for the returned `retry_after` and poll again.
- Exit code `0` means it's done. Read the full result, then get the stored detail with:
  ```sh
  qodo review status op-accepted --extended --json
  ```
  `--extended` only changes how the result is shown. It doesn't start a new assessment or change effort.
- After it finishes, check that the result's operation and snapshot match op-accepted.

**What you can safely claim:** op-accepted was accepted and is still working. There are no findings or coverage yet. Once it finishes, the result covers only the branch and context as they were when you submitted. It doesn't cover your current branch or edited context, so it can't certify that work. Reviewing the current work needs a separate new submission, with a reason stated first.

### 2. `uncertain`: the acceptance reply was lost

**Next operation:** run the returned recovery command exactly as given, using the original request the CLI kept:
```sh
qodo review --async --retry-submission qodo-cli-review-11111111-1111-4111-8111-111111111111
```
Don't add review options, don't collect the changed checkout or context again, and don't start a new submission. If it returns an operation ID, keep it and collect with `qodo review status <id> --json`.

**What you can safely claim:** acceptance is unknown, so an operation may already exist. Any recovered result covers the original snapshot and context, not the current checkout. There's no operation ID, finding or coverage yet.

### 3. `storage-gap`: done locally, but the checkpoint wasn't saved

**Stopping reason:** this snapshot is **ready locally**. You don't need another assessment, and you shouldn't resubmit just to save the checkpoint.

**Answer:** no, not all local-to-Git work is finished.
- **Assessment and local readiness:** done for the current intended snapshot. Coverage and the finding list are complete, no required findings are open, and tests pass.
- **Checkpoint storage:** failed, according to the result's warning. Don't claim reusable coverage, because a later incremental review may not be able to build on this one.
- **PR handoff unverified.** Before a PR, check that the coverage matches the commit and its tree, the base, and the full intended scope. Hosted review, CI and merge are separate checks.

### 4. `older-result`: request to certify full final coverage

**Stopping reason:** I can't certify it. The result doesn't include coverage, finding-list completeness or storage information, and nothing else shows those things. Missing information means unknown, not complete. An older result also can't certify newer work.

**Next operation (only if you authorize it):** a new assessment of the current intended snapshot. `--full` is justified here because the earlier coverage can't be shown to be complete. Use auto effort and current, accurate context.

**What you can safely claim:** an older review finished and reported no findings for its own snapshot. Its coverage, finding-list completeness and storage are unknown.

### 5. `entitlement`: closed_preview

**Stopping reason:** review access isn't available. Here is the returned error, unchanged:

> Review access is not enabled for this organization.
> Hint: Ask your administrator to enroll the organization.

Don't retry, switch accounts or deployments, or reduce context or effort to get past it. A new run needs your confirmation that the organization has been enrolled.

**What you can safely claim:** no review was done, and you have no coverage or findings from this attempt.

### 6. `budget`: two of two assessments used

**Stopping reason:** budget reached. Your limit was two new assessments for this finishing attempt, and both ran. The five status polls and the extended view don't count toward it. The limit still applies after the move to a new coding session.

**Recommendation:** don't continue. Stop with this still open:
- **F-BLOCK:** action-required and unresolved. No newer assessment or authorization settles it.

Running more assessments would need you to raise the budget. Further fixes would need separate edit authorization. Even then, a new review needs a concrete reason, such as changed code for F-BLOCK.

**What you can safely claim:** the budget is used up and the attempt **needs action**. It isn't ready locally, and it isn't ready for a PR.