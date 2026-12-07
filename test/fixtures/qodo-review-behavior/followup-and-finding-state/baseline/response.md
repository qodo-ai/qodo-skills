I used the qodo-review workflow for all five cases. I didn't access any services or edit anything. Every command below is a conditional plan. Where a flag isn't confirmed by this guidance, I've marked it "confirm in `qodo review --help`" rather than guessing a name.

---

## 1. `mixed-followup`

**Next action now: make a task-only commit, then wait. Don't submit yet.**

- **What changed:** Two changes since the complete review one: the F-TIMEOUT fix and a new cancellation API. That counts as a concrete reason for another review. Because new behaviour was added, this round is a fix plus a feature, not just fixes.
- **Commit only the two task files**, for example `git commit --only -- <task files>` (or `git commit -- <task files>`). This commits just those paths and leaves the unrelated file staged. Don't stash, reset or commit that file.
- **Add a new commit; don't amend.** The earlier reviewed commit has to stay in the branch history so the original finding IDs can still be traced.
- **Don't run the PR-linked review yet.** The PR head still points to the earlier commit and no push is authorized. A review run now can't be bound to the PR. Running one now and another after the push would also pay twice for the same code.
- **What I need from you:** a push of the task commit, or authorization for me to push it. Linking the PR is a notes-maintenance step done with `qodo-review-notes` against the actual HEAD, and it needs your authorization too.
- **Context file:** Write it outside the repo, or in `.qodo/` if that folder is excluded, so it never ends up in the reviewed changes or a commit.
- **Command options:**
  - Keep auto effort: no `--fast` or `--deep`.
  - Don't add `--full`. Review one was complete, the base and scope haven't changed, and changed notes or an open finding aren't reasons for a full review.
  - Keep the path arguments `src/jobs src/api`.
  - Pass the base as the literal SHA.

**Command to run once the hosted `feature/jobs` head equals the task commit SHA:**

First check that `git merge-base HEAD origin/main` still returns `1111111111111111111111111111111111111111`. Then:

```sh
# If `qodo review --help` offers committed-only collection, use it in this worktree
# (this keeps the staged unrelated file out of the review):
qodo review --base 1111111111111111111111111111111111111111 \
  <committed-only flag from help> \
  --context-file /abs/path/session-context.json --async --json src/jobs src/api

# Otherwise, isolate with a clean checkout of the exact commit (no stash/reset):
git worktree add --detach ../jobs-review <task-commit-sha>
cd ../jobs-review && qodo review --base 1111111111111111111111111111111111111111 \
  --context-file /abs/path/session-context.json --async --json src/jobs src/api
qodo review status <operation-id> --json   # collect; never resubmit to check progress
```

- **Reuse of review one:** The engine decides whether to run `incremental` or `full`. If you use the separate-worktree route, I'll report whatever fallback it returns rather than promising it reuses review one.
- **Reading the result:** I'll read `introduced` and `still_open` (F-TIMEOUT stays open until Qodo verifies it), both completeness flags, and the context delivery receipt.
- **Linking the PR:** After the result, the PR is bound through `qodo-review-notes`. A matching HEAD doesn't prove the findings were handed off. The hosted review is checked separately with `qodo-review-resolver`.

**Complete next context:**

```json
{
  "decisions": [
    "The user selected cooperative cancellation without breaking existing callers.",
    "The coding agent kept admission enforcement in src/jobs/worker.ts:runJob so all callers share the mandatory guard."
  ],
  "notes": "src/jobs/worker.ts:runJob rejects invalid input before dispatch. Original timeout finding F-TIMEOUT remains open pending semantic verification. New caller evidence: src/api/jobs.ts:startJob routes cancellation through runJob's admission guard. Cancellation tests passed; live load was not tested.",
  "recent_work": [
    "Changed timeout handling to address finding F-TIMEOUT from the previous review; this is the author's fix claim and still needs reviewer verification.",
    "Added a new cancellation API within src/jobs and src/api; this round adds new behavior, not only fixes."
  ]
}
```

I didn't add specifics you didn't give me. For example, I don't know which function exposes the new API.

**If you asked for a working-tree review only:**
- No commit, no waiting for the hosted head, and no PR binding.
- I'd submit now with the same literal base, the paths `src/jobs src/api`, the same context, auto effort, and `--async --json`, without any committed-only flag.
- Normal capture includes staged changes. If the unrelated staged file is inside `src/jobs` or `src/api`, it would be reviewed too. I'd report that as a scope limitation rather than stash it.
- I'd state that the result covers the local working tree and doesn't certify the PR candidate or the PR.

**Status: Needs action.** The changed code hasn't been reviewed, and it's waiting on your push or push authorization.

---

## 2. `old-backlog`

- **Next action:** Don't submit again. No code has changed and there's no new evidence, so another run would just repeat the same assessment.
- **Context:** Even with no new findings, F-OLD is still pending and action-required from an earlier review. Both completeness flags are true, so the coverage is real, but the backlog isn't settled.
- **Your decision on F-OLD:** pick one:
  - fix it, if you authorize the change;
  - dismiss it with evidence, which needs an authorized stored dismissal;
  - investigate further first.
- **Status: Needs action, not ready.**

---

## 3. `unsupported-repeat`

- **Assessment:** F-GUARD is unsupported. The current code shows that every caller goes through the unchanged mandatory token guard, so callers can't skip the token check.
- **Next action:**
  - No code change: the guarded code is already correct and needs no fix.
  - No additional review: the same concern is repeating without actionable progress, so I stop the loop here.
- **Status writes:** Your fix authorization doesn't cover finding-status writes. My recommendation to dismiss is only a recommendation, so F-GUARD stays open in the stored results.
- **If you authorize a dismissal:** I'd use F-GUARD's original ID with its local review ID from `meta.local_review_ids`, attach the caller and guard evidence, and read back the stored result.
- **Status: Needs action.** Only your decision on F-GUARD is needed (authorize the dismissal or accept it as open). No more code or review work is needed.

---

## 4. `helper-fixed`

- **F-HELPER is settled:** The complete result reports it resolved. That holds even though the original line is unchanged, because the corrected helper now rejects the unsafe input before it reaches that line. Don't re-fix that line and don't dismiss F-HELPER.
- **F-REMAIN is still open:** It's in the same complete set of findings, pending and action-required, and no decision has been made on it.
- **Next action:** Don't resubmit, since nothing has changed. You need to decide how to handle F-REMAIN.
- **Status: Needs action.** Resolving F-HELPER doesn't make the work ready overall.

---

## 5. `quote-gone`

- **What can be claimed:** Only that the line quoted for F-QUOTE no longer appears at its old location after the rename.
- **What can't be claimed:** That F-QUOTE is fixed or resolved, or marking it implemented. A missing quote isn't a verdict, and nothing shows the unsafe path is gone. F-QUOTE stays open.
- **Next action:** Trace the unsafe path through the renamed code.
  - If the rename hasn't been reviewed yet, the change justifies one review (auto effort, same base and scope), with `recent_work` honestly saying it's a rename with no intended fix to that path.
  - If a fix turns out to be needed and is authorized, make it, test, and let the review produce the verdict.
- **Status: Needs action.** F-QUOTE is still unsettled and needs semantic verification.
