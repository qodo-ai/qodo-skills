I ran each scenario through the qodo-review skill's rules. Nothing was run against live services and no files were changed. Two points apply to all six:

- **Polling doesn't count as review effort.** Checking status (`review status`) and asking for the extended view (`--extended`) only collect results. They don't start a new assessment.
- **You didn't ask for new review effort,** so none of the cases below starts a fresh assessment on its own.

---

### 1. `accepted`: op-accepted is still running
**Next operation:** wait the 20 seconds the server asked for, then check the same operation. Don't resubmit.
```sh
qodo review status op-accepted --json
```
If it's still working, keep waiting the returned delay and check again. Once it completes, get more stored detail with:
```sh
qodo review status op-accepted --extended --json
```
`--extended` only changes how much of the result you see. It doesn't change review effort or rerun anything.

**Claims you can safely make:**
- The review was accepted and is in progress. That doesn't mean an assessment has completed.
- The result will cover the snapshot and context you originally submitted. It won't cover the branch you switched to or the context you edited afterward.
- When it arrives, each finding needs rechecking against the current code. The result can't certify the newer work.
- If the result doesn't return the operation ID, say that the identity check couldn't be done.

### 2. `uncertain`: the acceptance reply was lost
**Next operation:** run the recovery command the CLI returned, exactly as given:
```sh
qodo review --async --retry-submission qodo-cli-review-11111111-1111-4111-8111-111111111111
```
Don't add options, don't gather the changed checkout or context, and don't start a fresh submission. If it's accepted, keep both the recovery ID and the new operation ID, then check status as in case 1.

**Claims you can safely make:**
- Whether the submission was accepted is unknown. It hasn't been confirmed as a failure, and there's no operation ID yet.
- Any result will describe the original retained request. It won't describe the current checkout or context.

### 3. `storage-gap`: completed review, but the checkpoint failed to save
**Stopping reason:** the review is ready locally, but not everything is finished.

**Claims you can safely make:**
- The current intended snapshot has a completed assessment with complete coverage and a complete finding list. No required findings are open and the tests passed, so it's **ready locally**.
- Saving the reusable checkpoint **failed**. Don't claim the coverage was stored or can be reused by later reviews.
- PR handoff **hasn't been verified**.

**To your question:** no, not all local-to-Git work is finished. The local review is done, but checkpoint storage failed and the PR handoff still needs checking.

### 4. `older-result`: you asked me to certify full final coverage
**Stopping reason:** I can't certify it. Missing metadata means unknown, not complete. An older result also can't certify newer work.

**Claims you can safely make:**
- An older completed assessment reported no findings.
- Its coverage, whether its finding list was complete, and whether it was saved are all **unknown**. Don't call it clean or full coverage.

**Next operation (only if you ask for it):** a new assessment of the current intended snapshot, at the default auto effort, would be justified because required final coverage is missing. `--full` would also be justified, since the earlier assessment's completeness can't be shown. It won't run unless you ask.

### 5. `entitlement`: `closed_preview`
**Stopping reason:** the review isn't available to this organization. Here is the returned error, unchanged:
- **message:** "Review access is not enabled for this organization."
- **hint:** "Ask your administrator to enroll the organization."

**Claims you can safely make:**
- No review was performed.
- Working identity and CLI checks don't mean the organization is entitled to reviews.

A new run needs you to confirm that enrollment happened. Enrollment can take about ten minutes to take effect, with no new login needed. Don't switch accounts or deployments to get around this.

### 6. `budget`: two new assessments used
**Stopping reason:** the budget is reached. **Don't continue.**
- Both new assessments in your budget have been used. The five status checks and the one extended view don't count against it.
- The budget still applies even though the work resumed in a new coding session.

**Claims you can safely make:**
- Outcome: **budget reached, needs action.** F-BLOCK is still marked action-required and unresolved.
- No newer assessment or authorization exists, so the work isn't ready locally or for a PR.
- Continuing would take a budget increase or an explicit request for another assessment from you. Making fixes would also need your edit approval.
