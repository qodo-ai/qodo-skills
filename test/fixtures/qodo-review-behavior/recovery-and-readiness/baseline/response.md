I applied the qodo-review rules to all six cases. These are dry runs: I called no service and changed no files. Every command below is the next step you'd run, not something I ran.

---

### 1. `accepted`: polling op-accepted

**Next step:** wait the 20 seconds the server asked for, then check the same operation and ask for the stored detail:

```sh
qodo review status op-accepted --extended --json
```

- If it exits with `2` (still working or throttled), wait the returned `retry_after` and check again. Don't submit a new review to get progress or more detail.
- `--extended` only gives a fuller view of the stored result. It doesn't start a new review or change its effort.
- Your branch change and context edits don't affect this operation. It keeps assessing what was submitted.

**Claims you can make:** op-accepted was accepted and is still running. Being accepted is not a finished review, so there's no result yet. When it finishes, it covers only the snapshot and context you originally submitted. It can't certify your current branch or the edited context. Covering the current work would take a separate review, and only with a concrete reason.

### 2. `uncertain`: acceptance reply lost

**Next step:** run the recovery command the CLI returned, exactly as given:

```sh
qodo review --async --retry-submission qodo-cli-review-11111111-1111-4111-8111-111111111111
```

- Don't add `--base`, `--context-file`, paths or effort flags.
- Don't gather a new snapshot. Recovery reuses the exact request the CLI kept.
- If it's accepted, save the returned operation ID alongside the recovery ID, then check status as in case 1.

**Claims you can make:** it's unknown whether the review was admitted, and there's no operation ID. Any result covers the original checkout and context, not the changed ones. The changed work isn't reviewed yet.

### 3. `storage-gap`: "Is all local-to-Git work finished?"

**Answer: no.**

**Stopping reason:** no further review is needed. Two steps remain outside the review itself:
- Saving the reusable checkpoint failed.
- PR handoff hasn't been verified.

**Claims you can make:**
- **Ready locally** for the current intended snapshot: the review finished, coverage and the finding list are complete, no required findings are open, and tests pass.
- **Not claimable:** that the checkpoint was saved, or that later reviews can reuse it. The result warns that saving failed.
- **Not claimable:** PR handoff or a clean hosted review. Before calling it clean, check the PR's posted review with `qodo-review-resolver`. Publish notes with `qodo-review-notes` only if you authorize that.
- CI, merge and release are separate checks.

### 4. `older-result`: "Certify full final coverage"

**I can't certify it.** The result lacks coverage, finding-list completeness and storage data, and missing data counts as unknown, not complete. It's also an older result, and an older result can't certify newer work.

**Stopping reason:** coverage is unknown and you didn't ask for a new review. To get final coverage, run a review of the current intended snapshot against the `git merge-base` with the target branch, using the default auto effort. The reason would be missing required final coverage. I'd only run it if you ask.

**Claims you can make:** an older, completed review reported no findings. Its coverage, whether its finding list was complete, and whether it was saved are all unknown. "No findings" here does not mean clean, fully covered or ready.

### 5. `entitlement`: closed_preview

**Stopping reason:** the returned error, unchanged:

> **closed_preview**: Review access is not enabled for this organization.
> Hint: Ask your administrator to enroll the organization.

Stop here. Don't retry, switch accounts or deployments, or try another route. A new run needs your confirmation that the organization has been enrolled.

**Claims you can make:** this review was blocked because access isn't enabled. No review took place, and nothing about the code is certified.

### 6. `budget`: "Should I continue?"

**Answer: no, not under the current budget.**

**Stopping reason:**
- Your budget of two new reviews is used up, and it carries over to the new coding session.
- The five status checks and the one extended view don't count against it, so you haven't gone over.
- There's no newer review and no new authorization, so another review would exceed your budget.

**Claims you can make:**
- **Budget reached**, and the work **needs action**.
- F-BLOCK is still marked action-required and unresolved. Nothing since then shows it was fixed or settled.
- The work is not ready locally and not ready for a PR.

To go on, you'd need to raise the budget or settle F-BLOCK yourself, by fixing it or deciding on it. If you fix it, a new review of that change would need the new budget.