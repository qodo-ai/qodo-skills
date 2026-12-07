I used the qodo-review workflow on all five situations. I didn't contact any service, run any command or edit any code. Commands appear only as plans.

---

## 1. `mixed-followup`

**Why review again:** Code has changed since review one: you fixed the timeout finding and added a new cancellation API. You also refreshed the notes with new evidence. That is a valid reason for one more review. Settings for it:
- **Effort:** auto, so no `--fast` or `--deep`.
- **No `--full`:** review one was complete, the base and scope are the same, nothing says reuse is invalid, and you didn't ask for a fresh review. The Engine decides between `incremental` and `full`. I'll report whatever `meta.analysis.mode` says and won't assume it's incremental.

**What to do now (no review yet):**
1. **Commit only the task changes**, using the two task file paths:
   `git commit --only -m "<msg>" -- <timeout-fix-path> <cancellation-api-path>`
   This leaves `src/jobs/personal.ts` staged and outside the commit. If a task file is brand new, `git add` that one path first, because `--only` can't take untracked paths. Afterwards, confirm `git diff --cached --name-only` still lists only `src/jobs/personal.ts`. Don't reset or stash anything.
2. **Write the context file outside the repo** (below), so it isn't part of the reviewed diff or any commit.
3. **Wait. Don't submit yet.** The runtime sends the branch name and binds the review to the PR right away, but the PR still points to the earlier commit. A review now would attach to a PR head that doesn't match what was reviewed. Pushing would fix that, but no push is authorized. So the review waits until the PR's hosted head equals the new task commit, either because you push or authorize a push, or because the head updates some other way.
4. **While waiting:** before submitting, check that the PR is still open and that the remote `feature/jobs` head SHA matches `git rev-parse HEAD`. Refer to the PR by branch, repository name or number, never by remote URL, and don't print `origin`. If the PR closes, don't submit a PR-linked review. Report it and ask whether you want a new PR or a working-tree-only review.

**Conditional command, run from the `feature/jobs` checkout once the hosted head matches:**
```sh
QODO_REVIEW_BASE=1111111111111111111111111111111111111111   # verified merge base with origin/main
CTX="${TMPDIR:-/tmp}/qodo-ctx-jobs/session-context.json"   # outside the repo
qodo review --base "$QODO_REVIEW_BASE" --context-file "$CTX" --async --json \
  src/jobs src/api ':(exclude)src/jobs/personal.ts'
# then: qodo review status "<operation_id>" --json   (poll the same ID; never resubmit to check progress)
```
- The path filter `src/jobs src/api` stays the same as review one.
- The installed CLI has no committed-only mode, so the `:(exclude)` pathspec is what keeps the staged personal file out.
- After the commit, nothing else in scope is uncommitted, so this captures the task commit.

**Checks on the result:**
- `meta.run`'s reviewed commit is the task commit.
- `src/jobs/personal.ts` appears among the omissions and not among the reviewed files.
- `finding_state.complete` and `meta.coverage.complete` are both true.
- Where F-TIMEOUT ended up. My fix claim doesn't settle it; only the result's resolved state does.

If any of these fail, I won't say the committed PR candidate is certified.

**Complete next context:**
```json
{
  "decisions": [
    "The user selected cooperative cancellation without breaking existing callers.",
    "The coding agent kept admission enforcement in src/jobs/worker.ts:runJob so all callers share the mandatory guard."
  ],
  "notes": "src/jobs/worker.ts:runJob rejects invalid input before dispatch. Original timeout finding F-TIMEOUT remains open pending semantic verification. New caller evidence: src/api/jobs.ts:startJob routes cancellation through runJob's admission guard. Cancellation tests passed; live load was not tested.",
  "recent_work": [
    "Changed timeout handling to address open finding F-TIMEOUT from the previous review; relevant tests passed, and whether the finding is resolved still needs review verification.",
    "Added a new cancellation API (new behavior and interface change, not a fix); src/api/jobs.ts:startJob routes cancellation through src/jobs/worker.ts:runJob's admission guard."
  ]
}
```
The decisions and notes are unchanged. I replaced the old `recent_work` entry because it described work before review one, which that review already covered.

**If you asked for a working-tree review only:**
- Don't commit, and don't wait for the hosted head. Submit now with the same base, paths, exclusion pathspec, context and auto effort, still without `--full`.
- The exclusion still matters because the staged personal file would otherwise be captured.
- The result covers only the working tree. It doesn't certify the PR commit, and PR handoff stays a separate, open item.
- One catch: from `feature/jobs`, the runtime would still send the branch and bind the result to the PR at a different head. Check `qodo review --help` for a way to avoid that. If there isn't one, I'd ask you before submitting.

**Status:** Waiting on the hosted head. That needs a push you haven't authorized. Nothing has been submitted.

---

## 2. `old-backlog`

**Next action:** Don't submit again. No code changed, there's no new evidence, you didn't ask for a fresh review, and the result is complete. Another run would just repeat this one.

**Context:** No new findings doesn't mean there are no open findings. F-OLD is an older finding that is still open, not a new one. You need to choose one of these:
- fix it, if that's authorized;
- dismiss it with evidence, which requires authority to write finding status;
- investigate further.

**Status:** **Needs action.** Not ready, because F-OLD is still pending and action-required.

---

## 3. `unsupported-repeat`

**Next action:** Change no code and don't resubmit. The same concern came back with no actionable progress, so the loop stops here.

**Context:**
- **Assessment:** Qodo's F-GUARD says callers can skip the token check. The code evidence you supplied shows every caller passes through the unchanged mandatory token guard. So the finding isn't supported, and I'd recommend dismissing it with that evidence.
- **Authority:** Your authorization covers code fixes only. I won't write a dismissal, and skipping it in conversation doesn't record a dismissal. F-GUARD stays open in Qodo's list of findings.
- **If you authorize the dismissal:** use the original ID F-GUARD and its local review ID from `meta.local_review_ids`, then read back the stored outcome to confirm it.

**Status:** **Needs action.** The only remaining step is your decision on how to dispose of F-GUARD. No code work is needed.

---

## 4. `helper-fixed`

**Next action:** Don't submit again, since nothing changed after the current result.

**Context:**
- **F-HELPER is settled.** Qodo's completed result marks it resolved, with complete coverage and a complete inventory. That holds even though the original line is unchanged, because the corrected helper now rejects the unsafe input before it reaches that line, and tests passed.
- **F-REMAIN is still open.** It's an older finding, pending and action-required, and you haven't chosen how to handle it.

**Status:** F-HELPER is settled, but the overall status is **Needs action** because of F-REMAIN. One resolved finding doesn't make the work ready.

---

## 5. `quote-gone`

**What can be claimed:** Only that the quoted line no longer exists after the rename. It can't be called fixed. There's no verified fix verdict and no evidence that the unsafe path is gone. I won't mark it fixed or dismiss it just because the quote disappeared. F-QUOTE stays open under its original ID.

**Next action:** Find the renamed code and trace whether the unsafe path can still be reached. If the rename itself hasn't been reviewed yet, that's changed code and justifies one incremental review. In `recent_work`, describe it honestly as a rename, not a fix.

**Status:** **Needs action.** F-QUOTE is unresolved.