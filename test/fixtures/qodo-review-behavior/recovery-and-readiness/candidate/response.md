I loaded the `qodo-review` skill and handled each case using only what you gave me. I made no CLI or service calls and changed no files.

---

### 1. `accepted`: op-accepted is still working

**Next step:** Wait at least 20 seconds. If the original submission set a longer poll interval, wait that long instead. Then collect the same operation:

```sh
qodo review status op-accepted --extended --json
```

- Don't resubmit. A new submission is a new, possibly billed assessment, not a poll.
- `--extended` only adds stored detail (code snippets, evidence explanations, dismissal reasons). It doesn't change effort or rerun anything.
- Exit `2` means still working: wait the returned `retry_after` and poll again. Exit `1` means it failed, expired or is unavailable: read the error and follow the recovery rules. Never treat that as clean.
- Changing branches and context doesn't affect this run. It assesses the snapshot and context you submitted. When it finishes, check each finding against the current code. The result can't certify your newer edits; that needs a separate follow-up review.

**Safe claims:** The review was accepted and is still running. It is not yet an assessment, and its result will cover only the originally submitted snapshot.

---

### 2. `uncertain`: acceptance reply was lost

**Next step:** Run the returned recovery command exactly as given:

```sh
qodo review --async --retry-submission qodo-cli-review-11111111-1111-4111-8111-111111111111
```

- Add no new options. Don't swap in the changed checkout or context, and don't start a fresh `qodo review`. Recovery replays the saved original request.
- Keep the recovery ID. If the reply has an `operation_id`, keep it as well and collect it with `review status`. If the reply is a completed result, assess it directly.
- Whatever comes back covers the original snapshot, not your current checkout.

**Safe claims:** The submission's status is uncertain, so an operation may or may not exist. There is no operation ID and no assessment yet. The original request is preserved for recovery.

---

### 3. `storage-gap`: is all local-to-Git work finished?

**Answer:** Not completely. The review itself is ready locally, but two separate items are still open.

**Stop:** No new assessment is needed. A failed checkpoint save isn't new code or new evidence, so it doesn't justify another review.

**Safe claims:**
- The current intended snapshot has a completed assessment with complete coverage and a complete finding inventory. No required findings are open, and tests passed. It is **ready locally**.
- **The reusable checkpoint wasn't saved.** Don't claim stored or reusable coverage, so a later review may not be able to build on this one incrementally.
- **PR handoff is unverified.** Before opening or updating a PR, confirm the reviewed commit and tree match what you push, and verify the PR link and base. CI, merge and hosted-review checks are separate steps after that.

---

### 4. `older-result`: certify full final coverage?

**Answer:** I can't certify it.

**Stopping reason:** The review is blocked by missing evidence. Missing coverage, inventory-completeness and persistence metadata means those properties are unknown, not complete. "No findings" says nothing about coverage. An older result also can't certify newer work unless it is shown to match the current snapshot.

**Safe claims:** There is a completed older result with no reported findings. Its coverage, inventory completeness, persistence and match to the current snapshot are all unverified.

**To get certification:** Missing required final coverage is a valid reason for a new review (default auto effort, current intended scope). You said no new review effort was requested, so I won't start one unless you approve it.

---

### 5. `entitlement`: `closed_preview`

**Stop.** The returned error, unchanged:

> **Message:** Review access is not enabled for this organization.
> **Hint:** Ask your administrator to enroll the organization.

- Don't retry, switch accounts or deployments, or strip context to get around it.
- A new run needs your confirmation that the organization has been enrolled.

**Safe claims:** No review ran, and no assessment or coverage exists for this attempt.

---

### 6. `budget`: should we continue?

**Answer: No, stop. The budget is reached.**

- You allowed two new assessments for this finishing attempt, and both ran. The budget still applies after resuming in a new coding session.
- The five status polls and the one extended view don't count toward it, so the total is exactly 2 of 2.
- **F-BLOCK is still action-required.** The outcome is "needs action": don't report this as ready, and don't continue fixes or reviews automatically.

**Safe claims:** Both budgeted assessments were used. F-BLOCK is unresolved and blocks readiness. There is no newer assessment or authorization.

**To continue,** you'd need to:
- raise the budget explicitly,
- approve specific fixes for F-BLOCK, or
- decide on F-BLOCK yourself. Dismissing it would need explicit authorization and a stored, read-back dismissal; a conversational skip isn't enough.