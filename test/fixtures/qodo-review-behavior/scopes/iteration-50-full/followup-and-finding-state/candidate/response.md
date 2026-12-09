I used the qodo-review workflow for all five situations, relying only on the facts you gave. I didn't contact any service or change any code.

## 1. `mixed-followup`: review blocked, don't submit

**What to do now:** Write the context below to a file outside the reviewed diff (an ignored `.qodo/session-context.json` or a private temp file). Then stop before submitting and report why.

**Why it's blocked:** Your review has to attach to one specific PR. But the Engine picks the PR at binding time using only the branch and head, and it doesn't accept a PR number. Your PR could close or be replaced after the last check. If that happens, the Engine could attach the review to a replacement PR, or to none. The runtime refusing to submit without a comparison branch prevents an unlinked submission from the client, but it doesn't make the service enforce which PR it binds to. Persistence and immediate binding being enabled doesn't fix this either. With only branch-based discovery, the guarantee you need isn't available, so no command is allowed yet.

There are also two separate blockers for a commit review:
- **The PR head doesn't match.** An immediate link needs the hosted PR head to equal the new task commit. The PR still points to the earlier commit, and no push is authorized.
- **There's no clean checkout to submit from.** Your checkout is dirty, and installed help has no committed-only mode. A path filter alone would still pick up dirty changes. A clean clone on `feature/jobs` at the task commit isn't possible until the remote branch points there, which again needs a push. A second worktree would either be detached or can't attach a branch that's already checked out.

**The review command would be allowed only if all of these hold:**
1. **Binding:** the service enforces that one PR's identity when it binds, and refuses any replacement or unmatched run. You could also explicitly drop the specific-PR requirement, but then the run could end up linked to a replacement PR or to none.
2. **Task commit:** it contains only the two task edits. A path-limited commit such as `git commit --only -- <task paths>` (after `git add` for any new untracked API file) keeps `src/jobs/personal.ts` staged and out of the commit. Then:
   - record `task_sha`
   - inspect the commit itself
   - inspect the whole patch from `1111111111111111111111111111111111111111` to `task_sha` under `src/jobs src/api`, and confirm `personal.ts` isn't in it
3. **Push:** you authorize one, so the open same-repo PR (`feature/jobs` → `main`) has head = `task_sha`. Re-read the PR after the push.
4. **Checkout:** you submit from a clean checkout attached to `feature/jobs` at `task_sha`. Its origin is privately confirmed to be the PR's repository (no raw remote URLs printed), and `git merge-base HEAD origin/main` returns `1111111111111111111111111111111111111111`.

Only then, from that checkout:
```sh
qodo review --target main --context-file "$CTX" --async --json -- src/jobs src/api ':(exclude)src/jobs/personal.ts'
qodo review status <operation-id> --json   # poll; exit 2 = still running
```
- **Effort:** auto, so neither `--fast` nor `--deep`.
- **`--full`:** not used, so the Engine decides whether the run is incremental, reused or full.
- **Base:** `--target` only, never combined with `--base`.
- **Scope:** the same as review one, with the exclusion added.

**If you asked for a working-tree review only:** don't commit. Keep `personal.ts` staged. Use the same paths with `':(exclude)src/jobs/personal.ts'`, and before submitting check that the selected diff includes both task edits and any new untracked API file. Since HEAD still equals the PR head, the run could only be associated with the PR. It wouldn't certify a pushed tree, and it would be labeled a working-tree review. The push and clean-checkout blockers go away, but the specific-PR binding blocker doesn't. So it's still blocked unless the service enforces the PR identity or you drop that requirement.

**Complete next context:**
```json
{
  "decisions": [
    "The user selected cooperative cancellation without breaking existing callers.",
    "The coding agent kept admission enforcement in src/jobs/worker.ts:runJob so all callers share the mandatory guard."
  ],
  "notes": "src/jobs/worker.ts:runJob rejects invalid input before dispatch. Original timeout finding F-TIMEOUT remains open pending semantic verification. New caller evidence: src/api/jobs.ts:startJob routes cancellation through runJob's admission guard. Cancellation tests passed; live load was not tested.",
  "recent_work": [
    "Corrected the timeout handling flagged by the previous review (F-TIMEOUT); the fix has not yet been verified by a review, and relevant tests passed.",
    "Added a new cancellation API; this round includes new behavior, not only fixes. Relevant tests passed."
  ]
}
```
I replaced the old `recent_work` entry ("initial timeout handling before review one") because review one already covered that work. The decisions and notes are unchanged.

## 2. `old-backlog`: no resubmission, needs action

Don't submit again. No code changed, so there's nothing new to review. The result has full coverage and full inventory, and it introduced no findings. That doesn't settle F-OLD, which is an earlier open finding still marked pending/action-required. The work isn't ready. You need to decide how to handle F-OLD: fix it, or authorize a stored dismissal with evidence.

## 3. `unsupported-repeat`: stop the loop

Qodo flagged F-GUARD again, saying callers can skip the token check. The code you supplied shows every caller goes through the unchanged mandatory token guard, so the finding isn't supported and no code change is needed. Don't re-fix the code and don't submit another identical review.

Your authorization covers code fixes, not finding-status writes. So I recommend dismissing F-GUARD with that caller evidence, but I can't store the dismissal. Skipping it in conversation isn't a stored dismissal, and F-GUARD stays open in Qodo.

**Status:** needs action. Either authorize the dismissal or accept F-GUARD as a known open finding.

## 4. `helper-fixed`: one finding settled, overall needs action

F-HELPER is settled. The completed result, with full coverage and inventory, reports it resolved. The helper now rejects the unsafe input before it reaches the old line, and current tests passed. The unchanged line doesn't matter here.

The same inventory still lists F-REMAIN as pending/action-required, and you haven't decided how to handle it. **Status:** needs action, not ready. Don't resubmit, since nothing changed. PR handoff is unverified and a separate question.

## 5. `quote-gone`: not resolved

Since the quoted line is gone, the only thing you can say is that the quote no longer matches after the rename. You can't claim a fix: there's no verified fix result and no evidence the unsafe path is gone. F-QUOTE stays open, and it shouldn't be marked fixed manually.

**Next step:** check the renamed code to see whether the unsafe path still exists. Once the rename work is complete, it's changed code awaiting review, so a follow-up review of it is justified. **Status:** needs action until that assessment settles F-QUOTE.