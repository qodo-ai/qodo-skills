I read the qodo-review Skill and its `local-triage.md` and `mcp-review.md` references. Nothing below has been run, written or changed. Every request is only proposed.

## 1. `metadata-only`: proposed write

**Request.** One batch works, because F-A and F-B share the review ID (L-ORIGINAL), the reason and the explanation. The schema has no key argument, so the key goes in host metadata. The arguments must not contain an invented `idempotency_key` field.

```json
tool: pr-review-dismiss
arguments: {
  "finding_ids": ["F-A", "F-B"],
  "local_review_id": "L-ORIGINAL",
  "reason": "false_positive",
  "explanation": "The mandatory caller guard rejects this input."
}
_meta: { "io.qodo/idempotency-key": "<K1: newly generated for this batch, e.g. a UUID>" }
```

**Keeping the key.** Generate K1 once, before sending. Save K1 together with the exact arguments in task state before the call goes out. This call returns no operation handle to poll, so if the response is lost, the only recovery is to replay the same request with K1 and identical arguments. Don't generate a new key, and don't change the arguments.

**Checking the outcome.** For each finding, look at the returned `status`, the stored `reason` and `explanation`, and `reconciled`. Then read back each finding's stored state.
- **Success:** `status: dismissed` with the requested reason and explanation. If `reconciled: false` comes back, it means the decision is saved but downstream sync is still pending.
- **Not a new write:** `already_dismissed` (compare the stored values with the request), `conflict` or `not_found`.
- **Afterwards:** report the outcome per finding. A dismissal does not count as review coverage.

## 2. `no-replay-transport`: don't send it

There is no key argument, no metadata path and no trusted CLI, so the host can't make a replay-safe write. The rule is: "do not submit an unprotected write." Your authorization doesn't override that.

**Next action:** report that replay-safe write capability is missing. Any one of these would unblock it:
- a host that can send `_meta`
- a schema that offers `idempotency_key`
- a trusted CLI

**What remains unperformed:** F-A and F-B have no stored dismissal and are still open in Qodo's state. The false_positive assessment backed by code and tests exists only in the conversation. It isn't a stored disposition.

## 3. `prior-outcomes`: nothing new was saved

- **F-A:** an earlier dismissal is still in place: `deferred` / "Awaiting a separate migration." `already_dismissed` keeps the original decision, so the requested false_positive reason and explanation were **not** saved. This is not a new successful write.
- **F-B:** `conflict` means it was not dismissed.
- **What succeeded:** only that the call ran without duplicating writes and the readback confirmed what is stored. No requested change was recorded.
- **Claims:** you can't claim the new reason or a clean review. The status is **Needs action**: F-B is unresolved and F-A's reason differs from what you asked for. Changing a stored reason isn't something this tool offers, and I wouldn't invent a way to do it.
- **F-B next step:** if the conflict comes from a stale review reference, run a fresh review and reassess F-B before acting again. That needs a new decision from you, because no new evidence or authority was supplied.

## 4. `saved-sync-pending`: one new key is justified

**What happened.** `status: dismissed` with the requested reason and explanation, confirmed by readback, means the false_positive dismissal of F-C is **saved**. Only downstream sync is incomplete (`reconciled: false`).

**Why the old key won't work.** The original operation is completed, so replaying with K1 would return the cached `reconciled: false` without running the handler. That wouldn't be a sync attempt at all. A new key is the only way to reach the idempotent endpoint, which keeps the stored decision and tries the sync again.

**Proposed request:**
- **Arguments:** exactly the same as before: `finding_ids: ["F-C"]`, `local_review_id: "L-CURRENT"`, `reason: "false_positive"`, and the original explanation.
- **Key:** `_meta["io.qodo/idempotency-key"]` = K2, a new key. Keep K1 and its receipt as the record of the original saved write.
- **If K2's response is lost:** replay K2 exactly. Don't create a K3.

**Expected result and checks:**
- The expected response is `already_dismissed`. Check that its stored reason and explanation match false_positive and the original text. This is a sync retry, not a new dismissal.
- Then read back the stored state:
  - `reconciled: true` means sync is complete.
  - `reconciled: false` again means stop and report sync as still pending. You allowed only one attempt.

## 5. `uncertain-write`: keep the original key

**Next action:**
1. Use the retained receipt to collect the original operation's result.
2. Only if collection can't produce a final result, replay the exact original request with the original key. If the operation already finished, that returns the original result; if it never ran, it runs once.
3. Read back F-C's stored state.

**A new key is not justified.** Whether the write was accepted is unknown, so the original request must stay the one being tracked. A new key would start a separate handler call while the first one is unresolved. A new key only becomes justified later, in the case 4 situation: the original operation is confirmed complete, the decision is saved but `reconciled: false`, and you permit a sync retry.

Until collection or readback succeeds, report F-C's dismissal as **unknown**, not saved. Keep the receipt and key as the recovery handle.