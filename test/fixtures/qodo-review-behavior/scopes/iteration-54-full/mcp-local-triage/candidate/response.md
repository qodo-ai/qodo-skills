I read the qodo-review skill along with its `local-triage.md` and `mcp-review.md` references. These are proposals only. I ran nothing, wrote nothing and changed no finding state.

---

### 1. `metadata-only`: proposed keyed dismissal

**Request:** one call, because both findings share the same local review, reason and explanation.

```jsonc
// tool: pr-review-dismiss
{
  "arguments": {
    "finding_ids": ["F-A", "F-B"],
    "local_review_id": "L-ORIGINAL",
    "reason": "false_positive",
    "explanation": "The mandatory caller guard rejects this input."
  },
  "_meta": { "io.qodo/idempotency-key": "<K1: new unique key, e.g. a UUID>" }
}
```

- The schema has no `idempotency_key` argument, so I don't add one. The key goes only in the documented `_meta` field.
- The IDs are the original finding IDs and their actual local review ID. No run ID or PR URL stands in for it.

**Keeping the key:**
- Before sending, store K1 together with the exact request: tool name, arguments in the same order and values, and `_meta`.
- The call returns synchronously and gives no operation handle, so there is nothing to poll.
- If the response is lost or unclear, the only recovery is to resend that exact request with K1. Use no new key and change no arguments.
- Keep K1 and the request after completion, along with the result.

**Checking the outcome:**
- Check `isError` first.
- Check each finding's outcome. `dismissed` counts as a new saved change only if the stored `reason` and `explanation` match the request. `already_dismissed`, `conflict` and `not_found` are not a new successful write.
- Report "status saved" and `reconciled` separately.
- Read back both findings' stored state before saying the dismissals were recorded.

### 2. `no-replay-transport`: don't send it

**Next action:** report that the replay-safe write capability is missing and stop. The dismissal tool has no key argument, the host can't send `_meta`, and there's no trusted CLI. Sending an unprotected write would skip required replay protection, even with your authorization and the verified evidence.

**Not done:** F-A and F-B have no stored dismissal and stay open in Qodo. A skip in conversation is not a stored dismissal. Your authorization and evidence (reason, explanation, L-ORIGINAL mapping) remain valid for later. Any of these would unblock it:
- a host that supports `_meta` keys
- a schema that accepts a key argument
- a trusted CLI

### 3. `prior-outcomes`: what the batch actually did

- **New writes that succeeded:** none.
- **F-A:** `already_dismissed`. The earlier decision (`deferred`, "Awaiting a separate migration.") stays stored. The requested `false_positive` reason and explanation were **not** saved, so I can't claim them.
- **F-B:** `conflict`. This is not a success, and F-B has no confirmed dismissal from this request.
- **Clean review:** can't be claimed. F-B is unsettled, F-A carries a different decision than the one requested, and a dismissal doesn't establish review coverage anyway.

**Next step:** report these outcomes, which the readback confirms, and stop. Changing F-A's reason or resolving F-B's conflict would need new evidence, new authority or a fresh review, and none was supplied.

### 4. `saved-sync-pending`: decision stored, sync still pending

**What happened:** the F-C dismissal is stored with the requested reason and explanation, and the readback confirms it. Only the downstream sync is incomplete (`reconciled: false`). This is not a failed write.

**Key handling:**
- Resending with the original key won't help. The original operation is complete, so a same-key replay just returns the stored result and never calls the status endpoint again.
- Your one permitted sync attempt therefore needs a **new invocation with a new key (K2)**, kept before sending:

```jsonc
// tool: pr-review-dismiss
{
  "arguments": {
    "finding_ids": ["F-C"],
    "local_review_id": "L-CURRENT",
    "reason": "false_positive",
    "explanation": "<identical to the stored explanation>"
  },
  "_meta": { "io.qodo/idempotency-key": "<K2: new, distinct from the original key>" }
}
```

- Business arguments are unchanged, so the decision is not altered. The idempotent endpoint keeps the stored decision and retries the sync.
- Keep both requests, both keys and both results. Neither call returns an operation handle, so there's none to keep.

**Checking:**
- Check `isError`.
- Expect `already_dismissed` or `dismissed` with the stored reason and explanation unchanged.
- Read `reconciled`. If it's `true`, report the sync as done. If it's still `false`, report the decision as stored but the sync incomplete, and stop because the single attempt is used.
- Read back again either way.

### 5. `uncertain-write`: recover, don't rotate the key

**Next action:** collect the retained operation using its receipt. That handle was actually returned, so it's the preferred way to recover the original call. If collection isn't possible or gives no terminal result, resend the **exact** kept request with its **original** key.

**New key: not justified.** The outcome is unknown, and an unknown outcome never permits switching keys. A new key could run the handler a second time instead of recovering the first call.

**After a terminal result:** check `isError`, the per-finding outcome and the stored reason and explanation, then read back. If the result shows the decision saved but `reconciled: false`, a further sync attempt would need separate permission, as in case 4. If neither collection nor replay gives an outcome, report that recovery wasn't possible and claim neither storage nor sync.
