I followed the qodo-review workflow for all six cases. These were synthetic inputs, so I didn't call any Qodo services and didn't change any files. The commands below are what would run next; none of them has been run.

---

### 1. `accepted`: next step is to wait, then check status
**Next operation:** wait at least 20 seconds (the server's delay, or the original poll interval if that is longer). Then check the same operation:
```sh
qodo review status op-accepted --json
```
- A "still working" response means wait the returned delay again and check `op-accepted` again. Don't resubmit and don't restart a pending run.
- Only after the standard result has been collected and saved, get the extended view: `qodo review status op-accepted --json --extended`. The extended view adds more stored detail. It doesn't change the review's effort or run a new review.

**Safe claims:** an operation was accepted and is in progress. Nothing has been assessed yet. When it finishes, the result covers **the branch and context as they were at submission**, not the branch you switched to or your edited context. It can't certify your current work. A new review of the current state would need its own reason, which you'd name before it runs. Your branch change is a reason, but don't submit until this run has been collected.

### 2. `uncertain`: next step is to run the recovery command exactly as returned
**Next operation:** run the command the CLI gave you, unchanged, from the original private review directory. Save its JSON to a new file there, and install that file as the receipt only if the command exits successfully:
```sh
qodo review --async --retry-submission qodo-cli-review-11111111-1111-4111-8111-111111111111 --json > "$dir/recovery.XXXXXX"
```
- Don't add review options, don't swap in the current checkout or new context, and don't make a fresh submission. The recovery replays the exact original request.
- If it returns an operation ID, keep both that ID and the recovery ID, then check status as in case 1. If it returns a review directly, assess it where it is.

**Safe claims:** it's unknown whether the review was accepted, and it may already exist. There's no operation ID yet. Any result covers the **original** snapshot, not the changed checkout or context.

### 3. `storage-gap`: ready locally, but not everything is finished
**Stopping reason:** the review work is done, so no new assessment is needed.

**Safe claims:**
- The current intended snapshot has a completed assessment with full coverage and a complete finding list. No required findings are open and tests pass, so it is **ready locally**.
- **The reusable checkpoint was not saved.** A later review can't build on this one.
- **PR handoff is unverified.**

**Answer to your question: no.** Not all local-to-Git work is finished. Local review readiness is met, but saving the checkpoint failed and the handoff to the PR hasn't been confirmed. Don't call it fully finished, and don't say the coverage was stored or can be reused.

### 4. `older-result`: I can't certify full final coverage
**Stopping reason:** review blocked by missing evidence.

The result has no data on coverage, on whether the finding list is complete, or on whether anything was saved. Missing data means unknown, not complete. "No findings" in an older, incomplete result doesn't settle earlier blockers or cover newer work. It also isn't established that this result matches your current snapshot.

**Safe claims:** an older assessment finished and reported no findings. Coverage, completeness of the finding list and storage are all **unknown**.

**Next operation, only if you approve:** a new auto-effort review of the current intended snapshot. The reason would be that required final coverage is missing. Use `--full` only if you want a fresh assessment, or if it's confirmed that the previous one was incomplete.

### 5. `entitlement`: stop
The review service returned:

> **closed_preview**: Review access is not enabled for this organization.
> Hint: Ask your administrator to enroll the organization.

**Stopping reason:** your organization doesn't have access to Qodo reviews. No retry, no account or deployment switch, and no stripped-down workaround.

**Safe claims:** no review ran and nothing was assessed. A new run needs your confirmation that the organization has been enrolled. Activation can take about ten minutes after enrollment, and no new login is needed.

### 6. `budget`: don't continue
**Stopping reason: budget reached.** Two of your two new assessments have been used. Status checks and the extended view don't count against the budget. Resuming in a new coding session doesn't reset it.

**Safe claims:** F-BLOCK is still **action-required**, so the outcome is **needs action**, not ready. No newer assessment or approval exists.

**Recommendation:** stop here. Another review of unchanged code would only report F-BLOCK again. Continuing needs two things from you:
1. A way to resolve F-BLOCK: approval to fix it, or a documented human decision about it.
2. An explicit increase in the budget.

After those, one more review would be justified by the changed code.
