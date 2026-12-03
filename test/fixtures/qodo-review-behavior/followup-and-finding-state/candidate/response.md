## 1. `mixed-followup`: submit one incremental follow-up

**Why submit:** There is changed code that hasn't been reviewed yet: a fix for the timeout finding and a new cancellation API. There is also new caller evidence and tests passed. That is a concrete reason for another assessment.

**Flags:**
- **Auto effort:** no `--fast` or `--deep`, because nothing calls for a light or deep pass.
- **No `--full`:** you didn't ask for a fresh assessment, review one was complete, and nothing says reuse is invalidated. Changed notes or an open finding don't justify `--full` on their own.
- **Same base and scope:** both are unchanged, so no path arguments.
- **No fixes-only claim:** the new API is new behavior, so the context describes both changes. The Engine decides whether this counts as a fix round.

**Complete next context:** Decisions and notes are kept as they are. `recent_work` is replaced, oldest first, with this round's two changes. The review-one entry is dropped because `recent_work` only covers changes since the previous review.

```json
{
  "decisions": [
    "The user selected cooperative cancellation without breaking existing callers.",
    "The coding agent kept admission enforcement in src/jobs/worker.ts:runJob so all callers share the mandatory guard."
  ],
  "notes": "src/jobs/worker.ts:runJob rejects invalid input before dispatch. Original timeout finding F-TIMEOUT remains open pending semantic verification. New caller evidence: src/api/jobs.ts:startJob routes cancellation through runJob's admission guard. Cancellation tests passed; live load was not tested.",
  "recent_work": [
    "Changed the timeout handling to address finding F-TIMEOUT from the previous review; whether it is semantically fixed has not been verified yet.",
    "Added a new cooperative cancellation API; src/api/jobs.ts:startJob routes cancellation through src/jobs/worker.ts:runJob's admission guard. This round includes new behavior, not only fixes."
  ]
}
```

**Command:** Save the context as a complete UTF-8 file with no BOM, kept out of the diff (for example, a git-ignored `.qodo/session-context.json`).

```sh
qodo review --base 1111111111111111111111111111111111111111 \
  --context-file .qodo/session-context.json --async --json
```

Then poll with `qodo review status <operation-id>` instead of submitting again.

**Final status:** Pending. F-TIMEOUT stays open until a completed result settles it. Check whether the result reports `incremental`, `reused` or `full`, and check how the context was delivered.

## 2. `old-backlog`: don't submit again; not ready

**Next action:** Decide how to handle F-OLD: fix it, or dismiss it with evidence and explicit authorization to write the status. Then review again only if code or evidence changes.

**Context:** The result is complete and shows no new findings. But nothing has changed since, so another review would just repeat it. No new findings doesn't settle F-OLD, which is still pending and action-required.

**Final status:** Needs action. F-OLD needs your decision.

## 3. `unsupported-repeat`: stop the loop

**Next action:** Don't change code and don't request another review. My recommendation is to dismiss F-GUARD, citing the current code evidence: every caller goes through the unchanged mandatory token guard, so the condition Qodo describes (a caller skipping the check) can't happen. You authorized code fixes, not finding-status writes, so I won't record a dismissal. If you want it stored, give explicit authorization. It would then use F-GUARD's original ID and its actual local-review ID, and I'd read the stored outcome back to confirm it.

**Context:** The same concern came back with no actionable progress. Changing guarded code or paying for an identical review won't help. Skipping it in conversation is not a stored dismissal.

**Final status:** Needs action, only to decide on the dismissal. No code change is needed, and F-GUARD stays open in stored state until a dismissal is authorized and verified.

## 4. `helper-fixed`: one finding settled, overall not ready

**Settled:** F-HELPER. The current completed result marks it resolved/implemented, with complete coverage and inventory, and current tests passed. The fix is real even though the original line is unchanged: the corrected helper rejects the unsafe input before it reaches that line.

**Not settled:** F-REMAIN is still pending and action-required, and you haven't chosen how to handle it.

**Next action:** Decide on F-REMAIN. Don't submit again until code or evidence changes.

**Final status:** Needs action. Resolving one finding doesn't make the work ready.

## 5. `quote-gone`: claim only that the quote moved

**What can be claimed:** The line F-QUOTE quoted no longer exists in that form after the rename. Nothing more. F-QUOTE can't be called fixed, resolved or gone, and it shouldn't be marked as fixed just because the quote disappeared.

**Next action:** Find the renamed code and check whether the unsafe path still exists. If it does, fix it (if authorized). If it's truly gone, gather that evidence. Then let a review settle the finding.

**Final status:** Needs action. F-QUOTE is still open and its semantic status is unverified.