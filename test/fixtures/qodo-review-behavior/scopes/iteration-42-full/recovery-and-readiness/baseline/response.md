Everything below is worked out on paper from your synthetic inputs and the qodo-review skill rules. I ran no commands, called no services and changed no files.

---

### 1. `accepted`: keep polling the same operation

**Next step:** wait the 20 seconds the server asked for, then poll the existing operation with the extended view:
```sh
qodo review status op-accepted --extended --json
```
- Exit `2` means it's still working: wait for the returned `retry_after` and poll the same ID again. Exit `0` means it finished: read the result, including warnings, coverage and the full set of findings. Exit `1` means it failed or is unavailable: read the error and follow the limited recovery steps. Never treat a failure as clean.
- Don't submit a new review to check progress or to get more detail. `--extended` only changes how much of the stored result you see. It doesn't change effort or start a new run.

**Safe claims:**
- op-accepted was accepted and is still running. Acceptance is not a completed assessment.
- When it finishes, the result covers only the snapshot and context you originally submitted. It says nothing about the new branch or the edited context.
- Your changed work needs its own review later, with refreshed context, once this result is collected and assessed.

### 2. `uncertain`: run the CLI's recovery command exactly

**Next step:** run the command the CLI returned, exactly as given:
```sh
qodo review --async --retry-submission qodo-cli-review-11111111-1111-4111-8111-111111111111
```
- It replays the original request the CLI kept. Don't add review options, don't refresh the context and don't collect the current checkout.
- If it's accepted, record the new operation ID alongside the recovery ID and collect with `qodo review status <id> --json`.

**Safe claims:**
- It's unknown whether the first submission was accepted. It is not a confirmed failure, and no operation ID exists yet.
- Any result covers the original snapshot and context, not the changed checkout.
- The changed work still needs review after this one is settled.

### 3. `storage-gap`: ready locally, but not everything is finished

**Answer:** no, not all local-to-Git work is confirmed finished.

**Next step:** no new assessment is needed. A failed checkpoint save is not a reason to resubmit unchanged code. What's left is the handoff: commit or push and bind the PR, using `qodo-review-notes` and `qodo-review-resolver` if you authorize that.

**Safe claims:**
- **Ready locally:** the current intended snapshot has a completed assessment with complete coverage and inventory, no required open findings, and passing tests.
- **Can't claim:** that the reusable checkpoint was saved, that later reviews can reuse this coverage, or that the PR handoff is verified.
- **Separate gates:** a hosted Qodo-clean status, CI and merge are still outstanding.

### 4. `older-result`: I can't certify full final coverage

**Stopping reason:** the result doesn't include coverage, inventory-completeness or persistence metadata. Missing metadata means unknown, not complete. "No findings" alone isn't clean, and an older result can't certify newer work.

**Possible next step (needs your request):** a fresh assessment of the current intended snapshot. Because the earlier coverage is unknown, it could justifiably use `--full`. You didn't ask for new review effort, so I'm not starting one.

**Safe claims:**
- An older completed run reported no findings.
- Its coverage, inventory completeness and persistence are unknown.
- **Outcome:** review blocked for final-coverage purposes.

### 5. `entitlement`: stop

The returned error, unchanged:
- **code:** `closed_preview`
- **message:** "Review access is not enabled for this organization."
- **hint:** "Ask your administrator to enroll the organization."

**Stopping reason:** this is an entitlement failure. No retry, no switching accounts or deployments, and no other way around it. A new run needs your confirmation that the organization has been enrolled.

**Safe claims:**
- No review was performed.
- **Outcome:** review blocked until the organization is enrolled.

### 6. `budget`: don't continue

**Answer:** don't start another assessment. Your budget of two new assessments is used up. The budget applies across sessions, so resuming in a new coding session doesn't reset it. The five status polls and the one extended view don't count against it, because they only fetched results.

**Next step:** none for now. Another assessment needs you to explicitly raise the budget. No newer authorization exists for fixing F-BLOCK either, so I wouldn't edit anything without one.

**Safe claims:**
- **Outcome:** budget reached.
- F-BLOCK is still marked action-required and unresolved, so the work is not ready locally.
- Nothing newer than those two assessments exists.

---

**Summary:**

| Case | Next step or stopping reason | Outcome |
|---|---|---|
| 1. `accepted` | Wait 20s, then `status op-accepted --extended --json` | Pending, covers only the original snapshot |
| 2. `uncertain` | Run the returned `--retry-submission` command exactly | Acceptance unknown |
| 3. `storage-gap` | No new assessment; checkpoint save and PR handoff still unverified | Ready locally only |
| 4. `older-result` | Stop; fresh review only if you ask for one | Review blocked (coverage unknown) |
| 5. `entitlement` | Stop until enrollment is confirmed | Review blocked |
| 6. `budget` | Stop; F-BLOCK still open | Budget reached, needs action |