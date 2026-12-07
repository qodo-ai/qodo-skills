I worked through each case with the qodo-review workflow. Nothing was run, submitted, committed or edited. `qodo` below means the installed command you already verified.

---

## 1. `mixed-followup`

**Next action:** Commit only the two task changes now. Don't submit a linked review yet. A follow-up review is justified because there's new code to review: the timeout fix and the new cancellation API. But the linked review can't be submitted until the PR's hosted head is your new commit, and you haven't authorized a push.

**Steps now (local only):**
1. Check the uncommitted changes in the task files (`git diff HEAD -- <task files>`). Look for hunks that don't belong to this task. If a task file has unrelated hunks that can't be split out, stop.
2. Commit only the task paths, so `src/jobs/personal.ts` stays staged and out of the commit:
   `git commit --only -m "<message>" -- <task files>`
   If the cancellation API added new files, `git add` those specific files first.
3. Check the result:
   - `git show --root --diff-merges=first-parent --ignore-submodules=none --format= --patch HEAD` should show both changes and nothing else.
   - `git diff --cached --name-only` should still list `src/jobs/personal.ts`.
4. Keep the original checkout as it is. It's still dirty, and your CLI has no committed-only mode. Filtering by path wouldn't help, because `personal.ts` is inside `src/jobs`. So the commit review has to run from a separate clean checkout.

**Status for now:** Waiting for the hosted head to change. F-TIMEOUT is still open. Your fix is your own claim until a review settles it. This isn't ready locally.

**Once the hosted head matches (conditional command):**
1. Make a clean clone of the same repository on `feature/jobs`. Don't use a detached worktree: it can't report the source branch, and `feature/jobs` is already checked out in the original checkout.
2. Read the PR again just before submitting, and stop if any of these fail:
   - The PR is still open. If it closed while you waited, stop. Don't fall back to an unlinked review.
   - It's a same-repo PR. Compare the canonical host and repository path privately and never print the remote URLs.
   - Source is `feature/jobs` and target is `main`.
   - The hosted head SHA equals `git rev-parse HEAD` in the clean clone.
   - `git merge-base HEAD origin/main` equals `1111111111111111111111111111111111111111`.
3. Submit with auto effort (no `--fast` or `--deep`) and no `--full`. Keep the same scope as review one. Put the context file outside the clone:
   ```sh
   qodo review src/jobs src/api --target main \
     --context-file "$CTX_OUTSIDE_REPO/session-context.json" --async --json
   ```
4. Collect the result with `qodo review status <operation_id> --json`. Then check:
   - the reported comparison is `main` at base `1111…`;
   - there's a PR binding receipt before you report any link;
   - which analysis mode the Engine used (`full`, `incremental` or `reused`). A fresh clone may have no review history to build on, so the mode may differ from the earlier run. Report what it says.

**Complete next context:**
```json
{
  "decisions": [
    "The user selected cooperative cancellation without breaking existing callers.",
    "The coding agent kept admission enforcement in src/jobs/worker.ts:runJob so all callers share the mandatory guard."
  ],
  "notes": "src/jobs/worker.ts:runJob rejects invalid input before dispatch. Original timeout finding F-TIMEOUT remains open pending semantic verification. New caller evidence: src/api/jobs.ts:startJob routes cancellation through runJob's admission guard. Cancellation tests passed; live load was not tested.",
  "recent_work": [
    "Changed timeout handling to address the earlier review's open finding F-TIMEOUT; the fix has not yet been verified by review.",
    "Added a new cancellation API; this round adds new behavior, not only fixes."
  ]
}
```
I dropped the old `recent_work` entry on purpose. It described work done before review one, and this field is for changes since the last review. Decisions and notes are unchanged.

**If you asked for a working-tree review only:**
- No commit and no clean clone. Submit from the original checkout and exclude the staged file by path:
  `qodo review src/jobs src/api ':(exclude)src/jobs/personal.ts' --target main --context-file <outside path> --async --json`
- First check that the selected diff and any eligible untracked files leave out `personal.ts`, and that it stays staged.
- No waiting is needed. Your local HEAD is still the commit the PR points to, so the PR checks above can pass now.
- Label the result a working-tree review. It can still attach to the PR, but it covers your local uncommitted state, not anything that has been pushed. It won't count as PR handoff coverage for the later commit, because that coverage must match the commit, its tree, the base and the full scope.

---

## 2. `old-backlog`

- **Submit again?** No. No code or evidence has changed and you haven't asked for a fresh review, so another run would add nothing.
- **Ready?** No. Status is **Needs action**. The review completed with full coverage and inventory, and it added no new findings. But F-OLD is an earlier finding that's still pending and marked action-required, so it still blocks.
- **Your decision on F-OLD:** either authorize a fix (then test it and review the changed code), or authorize a stored dismissal with code evidence. Skipping it in conversation doesn't dismiss it.

---

## 3. `unsupported-repeat`

- **Assessment:** Qodo raised F-GUARD again. The concern is that a caller can skip the token check. Your code evidence shows every caller goes through the unchanged, mandatory token guard, so the finding isn't supported. No code change.
- **Next action:** Stop the loop. Don't re-fix guarded code, don't widen the task, and don't buy another review of unchanged code.
- **Limits:** You authorized code fixes, not finding-status writes, so I can't store a dismissal. F-GUARD stays open in Qodo's inventory.
- **Final status:** **Needs action.** The remaining decision is yours: authorize a stored dismissal that cites the guard and its callers, or leave F-GUARD open.

---

## 4. `helper-fixed`

- **Settled:** F-HELPER is resolved. The current completed review reports it implemented with full coverage and inventory, and current tests pass. It doesn't matter that the original line is unchanged: the helper now rejects the unsafe input before it reaches that line.
- **Overall:** **Needs action**, not ready. The same full inventory still has F-REMAIN pending and action-required, and you haven't decided how to handle it. One resolved finding doesn't make the change ready.
- **Next action:** Don't resubmit, since nothing has changed. Decide on F-REMAIN: fix it, or authorize a dismissal with evidence.

---

## 5. `quote-gone`

- **What can be claimed:** Only that the quoted line moved or disappeared in a rename. A missing quote doesn't prove a fix: there's no fix verdict and no evidence that the unsafe path is gone. F-QUOTE stays open, and it shouldn't be marked fixed by hand.
- **Next action:** Check whether the unsafe path still exists in the renamed code.
  - If it does, fix it (with authorization), or keep it open and visible.
  - If the rename hasn't been covered by a completed review yet, that's a valid reason for an auto follow-up. In that case `recent_work` should describe it honestly as a rename, not a fix.
- **Final status:** **Needs action**, with F-QUOTE unresolved.