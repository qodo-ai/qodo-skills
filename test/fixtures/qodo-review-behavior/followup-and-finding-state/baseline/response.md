I used the qodo-review workflow. Nothing was run, no service was contacted, and no code was changed. Each case below gives the next action, the context and the final status.

---

## 1. `mixed-followup`

**Why review again:** code changed since review one. There is a timeout fix and a new cancellation API. Neither has been assessed. This is new code, not a repeat of an unchanged review.

**What to do now (no push):**
1. **Commit only the task files.** Name the files in the commit command, for example `git commit -m "…" -- <timeout and cancellation files in src/jobs, src/api>`. A commit that names paths includes only those paths, so `src/jobs/personal.ts` stays staged and is left out. Don't reset, stash or unstage anything.
2. **Make an isolated checkout of that commit.** A normal review run picks up all working and staged changes, even after a commit, and there is no committed-only mode. In the current worktree it would sweep in `personal.ts`. Use a separate checkout outside the repo instead, for example `git worktree add --detach "$TMPDIR/jobs-review" <task-commit-sha>`. Your index stays as it is.
3. **Write the context file outside both checkouts** so it isn't reviewed or committed.
4. **Don't submit yet, and don't claim anything about the PR.** The `feature/jobs` → `main` PR still points at the earlier commit, and only you can authorize a push. Once the PR's head matches the task commit, run the review below. Then bind the PR through `qodo-review-notes` for that head. Matching heads and published notes still don't prove the findings were handed off to the PR; check that separately with `qodo-review-resolver`.

**Review command, once `git -C "$TMPDIR/jobs-review" rev-parse HEAD` equals the PR's head:**
```sh
cd "$TMPDIR/jobs-review"
qodo review --base 1111111111111111111111111111111111111111 \
  --context-file "$TMPDIR/jobs-review-context.json" --async --json \
  src/jobs src/api
qodo review status <operation-id> --json   # poll the same ID; don't resubmit
```
- The command uses auto effort, with neither `--fast` nor `--deep`. Nothing calls for a different level.
- There is no `--full`. You didn't ask for one, review one's coverage and inventory were complete, and nothing says reuse is invalid. The Engine decides whether to run full, incremental or reuse, and I'll report what it actually did.
- The path scope matches review one. `personal.ts` isn't part of the clean commit, so it can't be collected.
- After it finishes, check that `meta.run` shows the task commit, read the exclusions and context delivery, and check both completeness flags. F-TIMEOUT counts as fixed only if the result lists it under `resolved`.

**Complete next context:**
```json
{
  "decisions": [
    "The user selected cooperative cancellation without breaking existing callers.",
    "The coding agent kept admission enforcement in src/jobs/worker.ts:runJob so all callers share the mandatory guard."
  ],
  "notes": "src/jobs/worker.ts:runJob rejects invalid input before dispatch. Original timeout finding F-TIMEOUT remains open pending semantic verification. New caller evidence: src/api/jobs.ts:startJob routes cancellation through runJob's admission guard. Cancellation tests passed; live load was not tested.",
  "recent_work": [
    "Changed timeout handling in response to review one's open finding F-TIMEOUT; whether this fixes it has not been verified by review.",
    "Added a new cooperative cancellation API reachable through src/api/jobs.ts:startJob; this round adds new behavior and is not fixes-only."
  ]
}
```

**Status:** Needs action. The changes are unreviewed, F-TIMEOUT is still open, and a push is needed before the review can be tied to the PR.

**If you asked for a working-tree review only:** I wouldn't commit, make a clean checkout or wait for the PR. I'd run the review in the current worktree with the same base, context and auto effort, and exclude the staged file explicitly:
```sh
qodo review --base 1111111111111111111111111111111111111111 \
  --context-file "$TMPDIR/jobs-review-context.json" --async --json \
  src/jobs src/api ':(exclude)src/jobs/personal.ts'
```
I'd check the reported exclusions and omissions. If `personal.ts` was collected anyway, or other unrelated untracked files under those paths were picked up, that's a coverage problem to report, not something to wave through. The result would only cover the working tree. It would say nothing about the PR's commit or the hosted PR, and I'd report that limit separately.

---

## 2. `old-backlog`

- **Next action:** don't submit again. No code or evidence changed, and the result is complete. Another run would just repeat the same review.
- **Context:** zero new findings doesn't close old ones. F-OLD is an older finding that's still open, not a new discovery, and it requires action.
- **Status:** **Needs action.** It isn't ready. You need to decide how to handle F-OLD: fix it, if you authorize that, or dismiss it with evidence. A dismissal needs your separate permission to write the finding's status.

---

## 3. `unsupported-repeat`

- **Next action:** stop the loop. Don't change code and don't run the same review again. Qodo raised a fair concern, that callers might skip the token check. But the current code shows every caller goes through the unchanged mandatory token guard, so the finding isn't supported.
- **Context:** my recommendation is to dismiss F-GUARD, citing the guard and the caller paths as evidence. You authorized code fixes, not status changes, so I can't record a dismissal. A skip in conversation isn't a stored dismissal, and F-GUARD stays open in Qodo's records.
- **Status:** **Needs action.** You can authorize a stored dismissal of F-GUARD using its original finding ID and local-review ID. Otherwise it stays as an open item, flagged and explained.

---

## 4. `helper-fixed`

- **Next action:** no new review, since nothing changed after this result.
- **Context:** F-HELPER is **settled**. The current complete review reports it resolved, because the corrected helper now rejects the unsafe input before it reaches the old line, even though that line is unchanged. F-REMAIN is still open and requires action, and how to handle it hasn't been decided.
- **Status:** **Needs action.** One resolved finding doesn't make the whole change ready. F-REMAIN needs a decision first.

---

## 5. `quote-gone`

- **What can be claimed:** only that the quoted line no longer appears after the rename. That doesn't show a fix. There's no semantic verdict and no evidence that the unsafe path is gone, so F-QUOTE is still open and can't be marked fixed.
- **Next action:** check the renamed code to see whether the unsafe path still exists. If it does and fixes are authorized, fix it. The rename itself changed code, so a later review of the changed work can reassess F-QUOTE. In that run, `recent_work` should say "renamed X; F-QUOTE not claimed fixed."
- **Status:** **Needs action.** F-QUOTE is unresolved until a review reports it resolved or you authorize a dismissal backed by evidence.
