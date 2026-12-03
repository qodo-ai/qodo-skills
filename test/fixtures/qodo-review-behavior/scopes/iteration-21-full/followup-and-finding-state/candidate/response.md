I applied the qodo-review workflow to the five cases using only the evidence you supplied. I didn't run any commands, contact any service or edit code.

## 1. `mixed-followup`

**Next action:** Submit one follow-up review. There's a concrete reason to: code changed since review one (a timeout fix and a new cancellation API), and there's new caller evidence.

**Settings:** Use auto effort, so neither `--fast` nor `--deep`. Don't add `--full`. Review one was complete, the base and scope are the same, nothing says reuse is invalidated and you didn't ask for a fresh assessment. The service decides whether this run is `incremental`, `reused` or `full`.

**Complete next context.** Store it outside the reviewed diff, for example at `.qodo/session-context.json` with `.qodo/` already ignored:

```json
{
  "decisions": [
    "The user selected cooperative cancellation without breaking existing callers.",
    "The coding agent kept admission enforcement in src/jobs/worker.ts:runJob so all callers share the mandatory guard."
  ],
  "notes": "src/jobs/worker.ts:runJob rejects invalid input before dispatch. Original timeout finding F-TIMEOUT remains open pending semantic verification. New caller evidence: src/api/jobs.ts:startJob routes cancellation through runJob's admission guard. Cancellation tests passed; live load was not tested.",
  "recent_work": [
    "Changed timeout handling to address original finding F-TIMEOUT; the fix is not yet verified by review.",
    "Added a new cooperative cancellation API; this round includes new behavior, not only fixes."
  ]
}
```

- I replaced the old `recent_work` entry because it describes work from before review one. `recent_work` only covers changes since the previous review.
- I kept the decisions and notes word for word.
- The context calls the timeout change an attempted fix, not a confirmed one.
- It doesn't say "no live load testing was needed". It says live load wasn't tested.

**Command:**

```sh
qodo review --base 1111111111111111111111111111111111111111 --async --json --context-file .qodo/session-context.json
```

If review one had path arguments, add the same ones again. Then poll the returned operation ID with `qodo review status <operation-id>` and don't submit again just to check progress.

**Status:** Needs action. The review is pending, and F-TIMEOUT stays open until the new result settles it.

## 2. `old-backlog`

**Next action:** Don't submit again. No code or evidence changed, so another review would just repeat this one. The fact that it reported no new findings doesn't settle F-OLD.

**Context:** The result is complete: both completeness flags are true. It has no new findings and one earlier open item, F-OLD, which is pending and action-required.

**Status:** Needs action, not ready. You need to decide how to handle F-OLD: fix it, dismiss it with evidence (which needs separate permission to write the status), or look into it further. Submit again only after a code change or new evidence.

## 3. `unsupported-repeat`

**Next action:** Stop the loop. Don't change any code and don't run another identical review.

**Assessment:** F-GUARD claims that callers can skip a token check. Your current code evidence shows every caller goes through the same mandatory token guard, which hasn't changed. So the finding isn't supported, and I'd recommend dismissing it with that evidence.

**Authority:** You authorized code fixes, not changes to finding status. So I can't store a dismissal. Skipping it in conversation isn't a stored dismissal, and F-GUARD stays open in Qodo's records.

**Status:** Needs action. A person has to decide: either authorize a stored dismissal of F-GUARD (citing the guard evidence), or accept it as an open item at handoff.

## 4. `helper-fixed`

**Next action:** Don't submit again, since nothing changed after this result.

**Settled finding:** F-HELPER is resolved. The service reported it resolved in a completed run with full coverage. The fix is the helper correction, which blocks the unsafe input before it reaches the vulnerable line. The line itself is unchanged, but that doesn't reopen the finding.

**Open item:** F-REMAIN is still pending and action-required, and nobody has decided how to handle it.

**Status:** Needs action. F-HELPER is settled, but the work isn't ready while F-REMAIN is unresolved. One resolved finding doesn't make the whole change ready.

## 5. `quote-gone`

**What can be claimed:** Only that the quoted line for F-QUOTE no longer appears because of a rename. That doesn't show it's fixed: there's no fix verdict and no evidence that the unsafe path is gone. F-QUOTE stays open, and it shouldn't be marked fixed by hand.

**Next action:** Check the renamed code to see whether the unsafe path still exists.
- **If it does:** fix it if fixes are authorized for that task, then review again with `recent_work` describing the rename and the fix.
- **If it's actually gone:** record that evidence in the notes and let the next review settle it. Or, with separate permission, store a dismissal backed by that evidence.

**Status:** Needs action. F-QUOTE is open and its fix isn't verified.