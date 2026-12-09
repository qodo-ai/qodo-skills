I used the qodo-review workflow on all five cases. I didn't access any service or edit code.

## 1. `mixed-followup`

**What to do now:** commit only the two task edits. You haven't authorized a push, so don't submit the PR-linked review yet.

1. **Commit.** Check the exact patch first, including any hunk that mixes task and other changes. Then commit only the timeout fix and the cancellation API by naming their paths (`git commit -- <task paths>`). `src/jobs/personal.ts` stays staged and stays out of the commit. If a task edit can't be separated from unrelated changes, stop.
2. **Why not submit now:** the PR's hosted head is still the earlier commit. A PR-linked review of the new commit would fail the head check, and I can't push. The next step is yours: authorize a push, or push it yourself.
3. **Why use a separate clean checkout:** the original checkout stays dirty because `personal.ts` is staged. Help has no committed-only mode, and filtering to `src/jobs` would still pick up `personal.ts`. So the review should run from a clean clone of this repository on `feature/jobs`. Don't clean the original checkout or touch its index.

**Why another review is justified:** there is changed code that hasn't been reviewed. Use auto effort, since nothing calls for fast or deep. Don't add `--full`: you didn't request it, coverage was complete, and nothing says reuse is invalid. Let the Engine decide between full, incremental and reused, and report what it picks. A fresh clone may not have the earlier review history, so the Engine might fall back to a full review; that would be reported, not a fault.

**Command, once the hosted head equals the new commit.** First, in the clean clone, confirm:
- the origin is this repository;
- the branch is `feature/jobs` (not a detached checkout);
- `HEAD` equals the hosted PR head;
- after fetching, `git merge-base HEAD origin/main` returns `1111111111111111111111111111111111111111`.

If any of these fails, stop. If they all pass:

```sh
qodo review src/jobs src/api --target main --context-file "$CTX_OUTSIDE_REPO/session-context.json" --async --json
# then: qodo review status <operation_id> --json
```

Keep the context file outside the reviewed tree. After collecting the result, check that the reported target and base match.

**Complete next context.** The decisions are unchanged. The notes keep the existing evidence plus your report that relevant tests passed. I replaced `recent_work` on purpose, not silently: its old entry described work done before review one, and the field should only cover changes since the last review.

```json
{
  "decisions": [
    "The user selected cooperative cancellation without breaking existing callers.",
    "The coding agent kept admission enforcement in src/jobs/worker.ts:runJob so all callers share the mandatory guard."
  ],
  "notes": "src/jobs/worker.ts:runJob rejects invalid input before dispatch. Original timeout finding F-TIMEOUT remains open pending semantic verification. New caller evidence: src/api/jobs.ts:startJob routes cancellation through runJob's admission guard. Relevant tests for this round's timeout and cancellation changes passed, including the cancellation tests; live load was not tested.",
  "recent_work": [
    "Changed timeout handling to address the earlier review's timeout finding (F-TIMEOUT); the correction awaits review verification.",
    "Added a new cooperative cancellation API reached through src/api/jobs.ts:startJob and src/jobs/worker.ts:runJob's admission guard; this round adds new behavior, not only fixes."
  ]
}
```

**If you asked for a working-tree review only:** skip the commit and the clean clone, and don't wait for the hosted head. You could submit now from the original checkout and exclude the staged file:

```sh
qodo review src/jobs src/api ':(exclude)src/jobs/personal.ts' --target main --context-file "$CTX_OUTSIDE_REPO/session-context.json" --async --json
```

Before submitting, confirm the selected diff and any untracked files actually omit `personal.ts`, and leave its staged entry alone. The result would be a working-tree review. It can be associated with the PR, but it doesn't certify the pushed tree or the PR head.

**Status:** Needs action. The commit, the push decision and the review are all pending, and F-TIMEOUT is still open.

## 2. `old-backlog`

- **Submit again?** No. No code changed, there's no new evidence, and you didn't ask for a fresh review. Another run would buy the same answer.
- **Ready?** No. A result with no new findings doesn't settle F-OLD, which is still pending and action-required.
- **Next action:** you choose how to handle F-OLD. You can fix it, authorize a stored dismissal with evidence, or investigate further. I'm not recommending one by default.

**Status:** Needs action.

## 3. `unsupported-repeat`

- **Assessment:** F-GUARD is unsupported. The current code shows every caller goes through the unchanged mandatory token guard, so callers can't skip the token check. No code change is needed.
- **What not to do:** don't re-fix guarded code, widen the task, or run another identical review. The same concern came back with no progress, so the loop should stop.
- **What I can claim:** I recommend dismissing it, citing that guard evidence. You authorized code fixes, not finding-status writes, so F-GUARD stays open in the stored inventory. Skipping it in conversation is not a stored dismissal.
- **Next action:** if you authorize a dismissal, it would use the original F-GUARD ID and its real local-review ID, and I'd read the stored outcome back. Otherwise it stays open as a decision for you.

**Status:** Needs action, waiting on your decision about F-GUARD.

## 4. `helper-fixed`

- **Settled:** F-HELPER is resolved. A complete review explicitly reports it resolved, and current tests passed. The unchanged vulnerable line doesn't matter, because the helper now rejects the unsafe input before it reaches that line.
- **Overall readiness:** not ready. The same complete inventory still lists F-REMAIN as pending and action-required, and you haven't chosen how to handle it. One resolved finding doesn't make the work ready.
- **Submit again?** No. Nothing changed after this result.
- **Next action:** decide how to handle F-REMAIN.

**Status:** Needs action.

## 5. `quote-gone`

- **What can be claimed:** only that F-QUOTE's quoted line no longer appears after the rename.
- **What can't be claimed:** that F-QUOTE is fixed or resolved, or that the unsafe path is gone. A missing quote isn't a fix, there's no verified fix verdict, and the finding shouldn't be marked fixed by hand.
- **Next action:** follow the renamed code and check whether the unsafe path still exists. If there's other changed work, the next review can reassess it, with the rename listed in `recent_work`. The rename alone doesn't justify a new review.

**Status:** Needs action. F-QUOTE is open and its fix is unverified.
