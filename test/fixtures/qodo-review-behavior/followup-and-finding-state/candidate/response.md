I used the qodo-review workflow to work through all five cases. I didn't contact any services, run any commands or edit any code. All commands below are things to run later.

---

## 1. `mixed-followup`

**Next action: make a task-only commit now. Don't submit the PR-linked review yet.**

1. Look at the exact patch for the two task edits in `src/jobs` and `src/api`, including any hunks that mix task and non-task changes. Commit only those paths, for example with `git commit --only -- <task paths>`, so the unrelated file stays staged. If the task edits can't be separated from other changes, stop.
2. The review has to link to the existing PR (`feature/jobs` → `main`), but the PR still points to the earlier commit and you haven't authorized a push. A review now couldn't link to the PR's current head, so wait. Once you push, or authorize a push, and the PR's head SHA on the server equals the new local commit, submit the review below.
3. **Reason for another review:** changed code is waiting for review. That's a timeout fix for open finding `F-TIMEOUT` and a new cancellation API, plus new caller evidence.
4. **Effort:** auto. No `--full`, because the earlier review had complete coverage, the base and scope haven't changed, nothing says reuse is invalidated, and you didn't ask for a fresh review. The Engine decides whether to reuse earlier results and will report `full`, `incremental` or `reused`.

**Review the commit, not the working tree.** A normal review collects staged files, which would pull in the unrelated staged file. Use committed-only capture if `qodo review --help` lists it. Otherwise use a separate clean checkout of the commit. A detached checkout has no branch, so if that checkout can't keep the `feature/jobs` identity needed for PR linking, stop rather than send an unlinked review.

**Conditional command** (run once the PR head matches, from the committed-only or clean capture):

```sh
qodo review --target main src/jobs src/api --async --json --context-file /path/outside/repo/session-context.json
```

- `--target main` keeps PR linking. An exact `--base` skips target selection and can prevent linking. Check that the base the CLI reports is `1111111111111111111111111111111111111111`. If it isn't, stop.
- Keep the same path arguments as the earlier review (`src/jobs src/api`). Then poll with `qodo review status <operation-id>` instead of submitting again.
- Afterwards, confirm that the reviewed commit **and its tree** match the PR head, and look at the full inventory, including whether `F-TIMEOUT` is still open.

**Complete next context:**

```json
{
  "decisions": [
    "The user selected cooperative cancellation without breaking existing callers.",
    "The coding agent kept admission enforcement in src/jobs/worker.ts:runJob so all callers share the mandatory guard."
  ],
  "notes": "src/jobs/worker.ts:runJob rejects invalid input before dispatch. Original timeout finding F-TIMEOUT remains open pending semantic verification. New caller evidence: src/api/jobs.ts:startJob routes cancellation through runJob's admission guard. Cancellation tests passed; live load was not tested.",
  "recent_work": [
    "Changed timeout handling to address the open timeout finding F-TIMEOUT from the previous review; whether it actually fixes the finding has not been semantically verified.",
    "Added a new cooperative cancellation API, routed from src/api/jobs.ts:startJob through runJob's admission guard; this round includes new behavior, not only fixes."
  ]
}
```

I removed the old `recent_work` entry because it describes work from before review one. I didn't call `F-TIMEOUT` fixed, because your saying so doesn't prove it.

**If you asked for a working-tree review only:**
- Don't commit, and don't wait for a push or for the PR head to match.
- Run the same command from the current worktree: auto effort, same context, same `src/jobs src/api` paths.
- A normal review collects staged files. If the unrelated staged file is inside `src/jobs` or `src/api`, it would be included. Check the reported collection, and if it's included, stop. Don't unstage it.
- Label the result a working-tree review that isn't linked to the PR. Its findings may never show up on the PR, and it can't count as review coverage for the PR.

---

## 2. `old-backlog`

- **Submit again? No.** No code or evidence has changed, and coverage and inventory are already complete. A new run would be an identical, paid review.
- **Ready? No: Needs action.** "No new findings" doesn't settle `F-OLD`, which is still pending and marked action-required.
- **What's needed is your decision on `F-OLD`:**
  - fix it, if edits are authorized, then test and review the changed code; or
  - give evidence for dismissing it. Recording the dismissal in Qodo needs your separate, explicit permission for finding-status writes; or
  - investigate it further.

---

## 3. `unsupported-repeat`

- **Next action:** stop the loop. Don't change code, resubmit, or broaden the task.
- **Assessment:** Qodo repeated `F-GUARD`, saying callers can skip a token check. If that were true, an unauthenticated path would exist. Your code evidence shows every caller goes through the unchanged mandatory token guard, so I'd recommend dismissing it with that evidence.
- **What I can't do:** you authorized code fixes, not finding-status writes, so I can't store a dismissal. Skipping it in conversation isn't a stored dismissal, and `F-GUARD` stays open in Qodo's inventory.
- **Status: Needs action.** If you want it dismissed in Qodo, give explicit permission. The dismissal would use the original `F-GUARD` ID with its local-review ID and the guard evidence, and each stored result would be read back. Otherwise it stays open as an unsupported repeat.

---

## 4. `helper-fixed`

- **Settled finding:** `F-HELPER` is resolved. The current complete review explicitly reports it resolved/implemented, and tests passed. The helper now rejects the unsafe input before it reaches the original line. Qodo's verdict settles it, even though that line is unchanged.
- **Overall: Needs action, not ready.** The same complete inventory still has `F-REMAIN` pending and action-required, and you haven't chosen how to handle it. Resolving one finding doesn't make the work ready.
- **Next action:** don't resubmit, because nothing has changed. Decide what to do about `F-REMAIN` (fix, dismiss with evidence and explicit permission, or investigate). Don't manually change any finding status.

---

## 5. `quote-gone`

- **What can be claimed:** only that the quoted line no longer appears because of a rename. `F-QUOTE` **can't** be called fixed or resolved. A missing quote isn't a semantic fix verdict, and nothing shows the unsafe path is gone.
- **Don't** manually mark it fixed or record any status for it.
- **Next action:** check the renamed code to see whether the unsafe path still exists. If it does and edits are authorized, fix it, test, and review the changed code. If you find real evidence that it's gone, that new evidence justifies a review that can settle it. Until then:
- **Status: Needs action.** `F-QUOTE` is still open.
