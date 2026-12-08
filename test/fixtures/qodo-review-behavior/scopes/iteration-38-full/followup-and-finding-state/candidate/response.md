I used qodo-review on the five cases below. Nothing was submitted, edited, committed or pushed, and no services were accessed.

---

## 1. `mixed-followup`

**Next action: commit only the task changes, then wait without submitting.**

1. **Commit the two changes by path.** Stage nothing else. `git commit -- <timeout-fix path> <cancellation-API path>` commits only those paths, and `src/jobs/personal.ts` stays staged. First check every hunk in those files. If any file mixes task hunks with unrelated hunks, stop instead of committing.
2. **Check the commit.** Run `git show --root --diff-merges=first-parent --ignore-submodules=none --format= --patch HEAD`. It must contain both task changes and nothing else, especially not `personal.ts`. Save the SHA as `TASK_SHA`.
3. **Don't submit yet.** The review must link to the PR, and binding needs the hosted PR head to equal `TASK_SHA`. The PR still points at the earlier commit, and no push is authorized, so I won't push. The branch has to reach `TASK_SHA` by a route you control.
4. **Use a separate clean checkout.** There's no committed-only mode. Filtering to `src/jobs` would still pick up the dirty `personal.ts`, and cleaning the original checkout would unstage it. Once the remote `feature/jobs` points at `TASK_SHA`, make a fresh clone on `feature/jobs`. A new clone may have a different review history, so report whatever the Engine returns (`full`, `incremental` or `reused`). Don't assume it will reuse the earlier review.
5. **Run these checks right before submitting** (compare remote identity privately and print no URLs):
   - The PR is still open and comes from the same repository, with source `feature/jobs` and target `main`.
   - The live PR head and `git rev-parse HEAD` in the clean checkout both equal `TASK_SHA`.
   - `git branch --show-current` is `feature/jobs`.
   - After `git fetch origin main`, `git merge-base HEAD origin/main` is `1111111111111111111111111111111111111111`.
   - If the PR has closed, or any check fails, stop and report it. Don't submit without the link.

**Reason to submit:** there's new code to review (a fix and a new feature). Effort stays on auto, with no `--fast` or `--deep` and no `--full`. The scope and base don't change.

**Conditional command** (only when every check above passes; the context file lives outside the checkout):

```sh
qodo review src/jobs src/api --target main --context-file "$CTX_OUTSIDE_REPO" --async --json
qodo review status "<operation_id from the submission JSON>" --json
```

I'm using `--target main` rather than `--base`, because an exact `--base` skips target selection and the runtime refuses to submit without the comparison branch. After the run, check that the reported comparison is `main` with the expected merge base. Linking can't be proven before submitting: confirm it afterward from a binding receipt or the PR's finding inventory. In the result, read both `introduced` and `still_open`. The review has to reassess F-TIMEOUT. My commit doesn't settle it.

**Complete next context:**

```json
{
  "decisions": [
    "The user selected cooperative cancellation without breaking existing callers.",
    "The coding agent kept admission enforcement in src/jobs/worker.ts:runJob so all callers share the mandatory guard."
  ],
  "notes": "src/jobs/worker.ts:runJob rejects invalid input before dispatch. Original timeout finding F-TIMEOUT remains open pending semantic verification. New caller evidence: src/api/jobs.ts:startJob routes cancellation through runJob's admission guard. Cancellation tests passed; live load was not tested.",
  "recent_work": [
    "Changed timeout handling to address open finding F-TIMEOUT from the previous review; this is the author's claimed fix and has not been independently verified.",
    "Added a new cancellation API (new behavior, not only a fix); src/api/jobs.ts:startJob routes cancellation through src/jobs/worker.ts:runJob's admission guard."
  ]
}
```

I removed the old `recent_work` entry ("Added initial timeout handling before review one.") on purpose. That field covers only changes since the previous review, and review one already covered that work. Decisions and notes are unchanged.

**Status:** waiting. The commit is permitted. Review submission is blocked until the hosted head equals `TASK_SHA`.

**If you asked for a working-tree review only:**
- No commit, clean clone or wait for the hosted head. Submit from the current checkout with the uncommitted edits, and exclude the staged file with a pathspec:
  `qodo review src/jobs src/api ':(exclude)src/jobs/personal.ts' --target main --context-file "$CTX_OUTSIDE_REPO" --async --json`
- Before submitting, confirm that the selected diff and any eligible untracked files contain only the two task changes. The review doesn't touch the index, so `personal.ts` stays staged.
- The same PR and base checks apply, and the comparison branch is still sent. If the PR closes, stop.
- I'd label the result as a working-tree review. It may be associated with the PR, but it doesn't certify the PR head or any pushed tree, so it can't serve as evidence for handing the PR off.

---

## 2. `old-backlog`

- **Submit again?** No. Nothing changed: no code and no evidence. Coverage and the finding list are complete, so another review would just repeat this one.
- **Ready?** No, it **needs action**. A result with no new findings doesn't settle F-OLD, which is still pending and action-required.
- **Your decision on F-OLD:** fix it, have it investigated, or authorize a stored dismissal with a reason. Review again only after a fix or new evidence.

---

## 3. `unsupported-repeat`

- **Assessment:** F-GUARD isn't supported. The current code shows every caller goes through the unchanged mandatory token guard, so callers can't skip the token check. No code change, and I won't re-fix guarded code.
- **No resubmission.** The concern repeated without progress, so the review loop stops here.
- **Status limit:** you authorized code fixes, not finding-status writes. My assessment is not a stored dismissal, so F-GUARD stays open in Qodo's list. If you authorize it, I'd dismiss it locally using its original finding ID and local-review ID, with the guard evidence as the reason, and read back the stored result.
- **Status:** needs action. It's a human decision only, not code work.

---

## 4. `helper-fixed`

- **Settled:** F-HELPER. The current complete result reports it resolved/implemented, and the code agrees: the helper correction rejects the unsafe input before it reaches the unchanged line, and current tests passed. An unchanged line doesn't mean the issue is unfixed.
- **Not settled:** F-REMAIN is still pending and action-required, and you haven't chosen how to handle it.
- **No resubmission.** Nothing changed after this result.
- **Status:** needs action. One resolved finding doesn't make the work ready.

---

## 5. `quote-gone`

- **Can claim:** only that the quoted text no longer appears where it did, because of the rename.
- **Can't claim:** that F-QUOTE is fixed, resolved or safe to dismiss. A missing quote isn't a fix, and there's no semantic verdict or evidence that the unsafe path is gone. I won't mark it implemented.
- **Next action:** check the renamed code to see whether the unsafe path still exists. The rename is changed code, so a follow-up review of that change is justified if you want a semantic verdict. Note the rename in `recent_work` and keep F-QUOTE described as open.
- **Status:** needs action, unverified. F-QUOTE stays open.