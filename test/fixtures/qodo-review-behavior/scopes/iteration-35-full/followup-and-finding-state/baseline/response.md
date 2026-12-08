I used the qodo-review workflow on all five cases. Nothing was run, submitted or edited. Every command below is what I'd prepare, not something that has been run.

## 1. `mixed-followup`

**What to do now:** Don't submit yet. The review has to link to the open PR from `feature/jobs` to `main`, and binding happens immediately. But the PR still points to the earlier commit and no push is authorized. A review submitted now would cover a snapshot that isn't the PR head. There is a real reason for another review: changed code (the timeout fix plus the new cancellation API) is waiting for review. It just has to wait until the hosted head matches.

1. **Commit only the task changes.** Name the two task files explicitly: `git commit -m "<message>" -- <the two task file paths>`. Naming paths commits only those files, so `src/jobs/personal.ts` stays staged. Check with `git diff --cached --name-only` that it's still the only staged file. Don't reset, stash or include it.
2. **Don't push.** Pushing the task commit to `feature/jobs` is your call (or a later authorization).
3. **Before submitting, check two things:**
   - The PR is still open.
   - The hosted head of `feature/jobs` equals the new task commit SHA. Compare SHAs only and don't print remote URLs.
   - If the PR has closed, don't submit a PR-linked review. Report that the target is gone, naming it by branch or PR number only.
   - If the hosted head moved to some other commit, don't submit either. Report the mismatch.
4. **Submit from the current `feature/jobs` worktree, not a separate clean checkout.** Installed help has no committed-only mode. A second worktree can't check out `feature/jobs` while it's already checked out here, and a detached checkout wouldn't send the comparison branch that binding depends on. Instead, isolate the scope with the existing paths and an exclusion pathspec. Before submitting, confirm that `git status --porcelain -- src/jobs src/api` shows only `personal.ts`. That way the scoped capture equals the committed candidate.

**Conditional command once the hosted head matches** (auto effort, unchanged base and scope, no `--full`):

```sh
qodo review --base 1111111111111111111111111111111111111111 --async --json \
  --context-file "$TMPDIR/qodo-jobs-round2/session-context.json" \
  src/jobs src/api ':(exclude)src/jobs/personal.ts'
# then collect: qodo review status <operation-id> --json
```

- **Effort:** auto, because there's no request for a quick or thorough review and no specific high-impact risk.
- **No `--full`:** the earlier assessment was complete and nothing says reuse is invalidated. The Engine decides whether the run is `full`, `incremental` or `reused`.
- **Context file:** it lives outside the repository and is never committed.

**After the result arrives, check:**
- The reviewed commit SHA in `meta.run` equals the task commit.
- `personal.ts` shows up only as excluded or omitted.
- Both completeness flags (`finding_state.complete` and `meta.coverage.complete`).
- Where F-TIMEOUT ended up. Your fix claim doesn't settle it.
- The context delivery receipts.

Report PR binding and persistence separately from the assessment. Whether Qodo is clean on the hosted PR still needs checking through `qodo-review-resolver`.

**Complete next context.** `decisions` and `notes` are kept as you gave them, plus one scope note. I replaced the single `recent_work` item ("Added initial timeout handling before review one.") because it describes work before the last review, not this round.

```json
{
  "decisions": [
    "The user selected cooperative cancellation without breaking existing callers.",
    "The coding agent kept admission enforcement in src/jobs/worker.ts:runJob so all callers share the mandatory guard."
  ],
  "notes": "src/jobs/worker.ts:runJob rejects invalid input before dispatch. Original timeout finding F-TIMEOUT remains open pending semantic verification. New caller evidence: src/api/jobs.ts:startJob routes cancellation through runJob's admission guard. Cancellation tests passed; live load was not tested. Scope: src/jobs and src/api, same base as review one; src/jobs/personal.ts is an unrelated staged change and is deliberately excluded.",
  "recent_work": [
    "Changed the timeout handling flagged by the previous review as F-TIMEOUT. Relevant tests passed; whether the finding is resolved has not been verified.",
    "Added a new cooperative cancellation API. This round adds new behavior, not only fixes. src/api/jobs.ts:startJob routes cancellation through src/jobs/worker.ts:runJob's admission guard."
  ]
}
```

**If you asked for a working-tree review only:**
- No commit and no waiting for the hosted head. You could submit now.
- Run the same command from the current worktree, with the same base, paths, exclusion, context and auto effort. Normal capture still picks up eligible untracked files inside the scope.
- The result would cover a dirty local snapshot. It wouldn't certify the PR candidate or count as PR coverage.
- Because the comparison branch is sent and binding is immediate, the result might still get attached to the PR. If it does, report that as a mismatch, since the PR head is the earlier commit.

## 2. `old-backlog`

- **Next action:** Don't submit again. No code changed, there's no new evidence and you haven't asked for a fresh assessment. An identical run can't settle F-OLD.
- **Context:** The assessment is complete, and the absence of new findings doesn't clear earlier ones. F-OLD is still required.
- **Your options for F-OLD:** fix it, have me investigate it, or authorize a stored dismissal backed by evidence. I'm not choosing for you.
- **Final status: Needs action.**

## 3. `unsupported-repeat`

- **Next action:** No code edit and no further review. The concern repeated without any actionable progress, so the loop stops here.
- **Context:** The current code shows every caller passes through the unchanged mandatory token guard, so F-GUARD isn't supported. I'd recommend dismissing it, citing that guard. But you authorized code fixes, not finding-status writes. Skipping it in conversation doesn't store a dismissal, and F-GUARD stays open in Qodo's inventory.
- **If you later authorize a dismissal,** it would use F-GUARD's original ID and its local-review ID from `meta.local_review_ids`, and I'd read back the stored result.
- **Final status: Needs action.** The only thing missing is your decision on the dismissal write. No code work remains for this concern.

## 4. `helper-fixed`

- **Next action:** Don't submit again. Nothing changed after this result.
- **F-HELPER is settled.** It's the one finding settled here: the completed, complete result reports it resolved, current tests pass, and the helper rejects the unsafe input before it reaches the unchanged line. The line itself being unchanged doesn't matter.
- **F-REMAIN is still pending.** It's action-required and its treatment hasn't been chosen. A resolved finding doesn't make the work ready overall.
- **Final status: Needs action** because of F-REMAIN.

## 5. `quote-gone`

- **What can be claimed:** Only that the quoted line no longer appears after the rename. Not that F-QUOTE is fixed: there's no semantic fix verdict and no evidence the unsafe path is gone.
- **Don't mark it resolved or dismiss it** just because the quote disappeared.
- **Next action:** Trace the renamed code to see whether the unsafe path still exists. If a completed review doesn't cover the renamed code yet, reviewing that changed code is a legitimate reason to submit.
- **Final status: Needs action.** F-QUOTE stays open until it's verified.