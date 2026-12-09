I read the qodo-review Skill and its `local-triage.md` and `mcp-review.md` references. Everything below is a proposal only. I ran nothing, called no services, wrote no files and changed no finding state.

---

### 1. `metadata-only`: proposed keyed dismissal

**Request** (one batch: F-A and F-B share the same review ID, reason and explanation):

```jsonc
// tool: pr-review-dismiss
{
  "finding_ids": ["F-A", "F-B"],
  "local_review_id": "L-ORIGINAL",
  "reason": "false_positive",
  "explanation": "The mandatory caller guard rejects this input."
}
// request metadata
"_meta": { "io.qodo/idempotency-key": "<K1>" }
```

- The schema has no `idempotency_key` argument, so I wouldn't add one. The replay key goes only in the documented `_meta` field.
- **Key retention:** generate K1 once for this action. Store K1 and the exact arguments before sending, then keep the returned result with them.
- **Uncertain response:** the call is synchronous and returns no operation handle, so there is nothing to poll. The only recovery is to resend the exact same request with K1. Lost responses never justify a new key.
- **Checking the outcome:** for each finding, check the returned status and the stored `reason` and `explanation` against the request, then read back the stored state.
  - `dismissed` with the requested values counts as success.
  - `reconciled: false` means the status was saved but downstream sync isn't finished. Report those two facts separately.
  - `already_dismissed`, `conflict` or `not_found` is not a new successful write.

### 2. `no-replay-transport`: don't submit

The host can't send `_meta`, the schema has no key argument and there's no trusted CLI. That leaves no replay-safe way to write, so the next step is to report that gap and not send an unprotected dismissal.

**Not done:** the false_positive dismissals of F-A and F-B under L-ORIGINAL. Nothing is stored. The code and test evidence still supports dismissal, but it isn't recorded. One of these would unblock it:
- a host that can send request metadata
- a schema that advertises a replay-key argument
- a trusted CLI with `--local-review-id` support

### 3. `prior-outcomes`

- **Succeeded:** the call and the readback. Both outcomes are confirmed exactly as returned.
- **F-A:** an earlier dismissal is still in place, with reason `deferred` and explanation "Awaiting a separate migration." That is not a new write. The requested `false_positive` reason and explanation were **not** saved.
- **F-B:** `conflict` is not success. F-B was not dismissed by this request.
- **What can be claimed:** neither the new reason nor a clean review. Dismissals never establish review coverage anyway.
- **Next:** report both outcomes as they are and stop. F-B's conflict and any change to F-A's stored reason would each need new evidence or authority. If the review reference turns out to be stale, the next step would be a new review and reassessment, not a retry.

### 4. `saved-sync-pending`

**What happened:** the dismissal of F-C was saved. Readback confirms `false_positive` with the requested explanation. Only downstream sync is unfinished (`reconciled: false`), so this is not a failed write.

**Why the original key won't work:** the original operation is completed, so replaying it with the same key just returns the stored result. The handler doesn't run again, so sync isn't retried.

**Proposed request:** one new call with the same business arguments and a new key, K2.

```jsonc
// tool: pr-review-dismiss
{ "finding_ids": ["F-C"], "local_review_id": "L-CURRENT",
  "reason": "false_positive", "explanation": "<the same stored explanation>" }
"_meta": { "io.qodo/idempotency-key": "<K2>" }   // new, retained before sending
```

- Keep the original request, its key and its receipt. Also keep K2, its request and its result.
- The status endpoint is idempotent and keeps stored decisions, so this call should only retry sync.
- If K2's response is lost, replay the exact K2 request. Don't create a K3.
- **Checking the outcome:** the result may come back as `already_dismissed` or `dismissed`. Either way, confirm the stored reason and explanation are unchanged, read back, and check `reconciled`.
- If `reconciled` is still `false`, report "stored, sync still pending" and stop. Only one attempt is permitted.

### 5. `uncertain-write`

**Next action:** collect the result using the retained operation receipt. If collection isn't possible, resend the exact original request with the original key.

A new key isn't justified, because the outcome is unknown, not confirmed stored. Rotating the key would start a new handler call instead of recovering the first one.

Once a final result arrives, check each stored outcome by readback. If it shows `dismissed` with `reconciled: false`, any sync retry falls under case 4 and needs that case's separate permission. If recovery fails, report the outcome as unknown and don't claim that the dismissal or sync happened.