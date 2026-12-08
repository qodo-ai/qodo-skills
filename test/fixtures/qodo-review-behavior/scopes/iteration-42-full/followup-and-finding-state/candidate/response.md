# Qodo review loop: five cases

I didn't access any services or edit any code. Everything below comes from your synthetic evidence and the qodo-review skill rules.

---

## 1. `mixed-followup`

**Next action: prepare the context and the commit, but do not submit yet.** Two things block submission:

1. **The PR still points to the earlier commit, and no push is authorized.** An immediate PR link needs the submitting HEAD and the live PR head to both equal the recorded task SHA. They can't match without a push.
2. **The engine can't guarantee the specific PR.** It picks a PR by branch and head when it binds and won't accept a PR number. If the current PR closes or is replaced after the last check, the engine could bind to the replacement. Since you need this specific PR, I have to stop before submitting. The runtime refusing to submit without the comparison branch prevents an unlinked review, but it doesn't make the engine enforce one PR's identity.

**What can be done now (local only):**
- **Commit only the task edits**, leaving the staged `src/jobs/personal.ts` staged. For example, `git commit --only -m "…" -- <timeout-fix paths> <cancellation paths>`, with those paths in `src/jobs` and `src/api`.
- **Check the commit:** inspect `git show --root --diff-merges=first-parent --ignore-submodules=none --format= --patch HEAD`, and confirm it has both changes and not `personal.ts`. Record the SHA.
- **Check the full patch:** inspect `git diff --no-ext-diff --no-textconv --ignore-submodules=none 1111111111111111111111111111111111111111 HEAD -- src/jobs src/api` to confirm no earlier commit adds unrelated work.
- **Keep the context file outside the repository.**

**Conditions under which the review command would be permitted (all must hold):**
- **Push:** you authorize pushing the task commit, and the live PR head then equals the recorded task SHA.
- **PR re-read just before submitting:** it must still be open and same-repo (not a fork), from `feature/jobs` to `main`. Compare the host and repository privately, without printing remote URLs.
- **Base:** after refreshing `origin/main`, `git merge-base HEAD origin/main` must still be `1111111…`.
- **PR identity at binding:** the engine or service must enforce this PR's identity when it binds. Today it doesn't, so this condition fails until that capability exists. The alternative is that you relax the requirement to "link by branch and head".
- **Clean checkout:** installed help has no committed-only mode, and the original checkout is dirty. So the review must run from a separate clean checkout of the task SHA, such as `git worktree add`. The original checkout and its staged entry stay untouched. A new checkout may have different review history, so the engine might not reuse the earlier review. I'd report whichever of full, incremental or reused it actually uses.

**Command, if all conditions hold** (run from the clean checkout; effort is auto; no `--full`, because the base and scope didn't change and nothing says reuse is invalid):

```sh
qodo review src/jobs src/api --target main --async --json --context-file /outside/repo/ctx.json
qodo review status <operation_id>   # nonempty .operation_id from the submission JSON
```

The stated reason for this round is changed code awaiting review: the F-TIMEOUT fix and the new cancellation API. After submitting, I'd check that the reported target is `main`, the base is `1111…`, and the snapshot is the recorded SHA.

**Complete next context:**

```json
{
  "decisions": [
    "The user selected cooperative cancellation without breaking existing callers.",
    "The coding agent kept admission enforcement in src/jobs/worker.ts:runJob so all callers share the mandatory guard."
  ],
  "notes": "src/jobs/worker.ts:runJob rejects invalid input before dispatch. Original timeout finding F-TIMEOUT remains open pending semantic verification. New caller evidence: src/api/jobs.ts:startJob routes cancellation through runJob's admission guard. Cancellation tests passed; live load was not tested. The author reports that the relevant tests for this round's timeout fix and cancellation API passed.",
  "recent_work": [
    "Changed the timeout handling to address the previous review's finding F-TIMEOUT. This is the author's fix and has not yet been verified by review.",
    "Added a new cancellation API. This round adds new behavior and an interface change, not just fixes."
  ]
}
```

I replaced the old `recent_work` entry ("Added initial timeout handling before review one") on purpose. That work came before review one, and `recent_work` should only describe changes since the previous review. The decisions and notes are unchanged except for one added sentence recording your test result. F-TIMEOUT stays open: your saying it's fixed doesn't prove it.

**If you asked for a working-tree review only:**
- **No commit.** Review the two uncommitted edits in the current checkout. They're identified as a working-tree review.
- **Exclude `personal.ts` explicitly.** It sits under `src/jobs`, so the path filter would include it. Use `qodo review src/jobs src/api ':(exclude)src/jobs/personal.ts' --target main --async --json --context-file …`. Before submitting, check the selected diff and any eligible untracked files.
- **No clean checkout.** It isn't needed, and `personal.ts` stays staged.
- **HEAD would match the PR head** (both are the earlier commit), but a link wouldn't certify the pushed tree, because the reviewed content is uncommitted.
- **Still blocked on PR identity.** If the link to this specific PR remains mandatory, I would still stop, for the same reason as above. A working-tree review could only run if you accept branch-and-head linking.

**Status: review blocked.** Required PR-identity enforcement isn't available and no push is authorized. The context and the task commit are prepared.

---

## 2. `old-backlog`

- **Submit again?** No. Nothing changed and there's no new evidence, and the current result is complete with no new findings.
- **Ready?** No. F-OLD is earlier backlog, not a new finding, but it is still pending and action-required.
- **Next action:** you decide how to handle F-OLD. You can authorize a fix, or authorize a stored dismissal with evidence. A dismissal is written using the original ID and its local-review ID, then read back to confirm it was saved.

**Status: needs action.**

---

## 3. `unsupported-repeat`

- **Assessment:** F-GUARD isn't supported. The current code shows every caller passes through the unchanged, mandatory token guard. So I'd recommend dismissing it, citing that guard.
- **Next action:** stop the loop.
  - No code edit: none is needed, and re-fixing guarded code isn't appropriate.
  - No identical re-review: it would repeat the same concern without progress.
  - No status write: fix authority doesn't authorize one.
- **What stays open:** skipping it in conversation is not a stored dismissal. F-GUARD stays open in Qodo's inventory unless you authorize a local dismissal. That would use the original ID and its actual local-review ID, the reason and explanation, and a read-back.

**Status: needs action (your decision on F-GUARD).** Nothing else in this case needs code work.

---

## 4. `helper-fixed`

- **Settled finding:** F-HELPER is settled. The current completed result, with complete coverage and inventory, reports it resolved, and current tests passed. The fact that the original line is unchanged doesn't matter: the helper now rejects the unsafe input before it reaches that line.
- **Overall readiness:** not ready. F-REMAIN, an original finding, is still pending and action-required, and its handling hasn't been chosen.
- **Next action:** no resubmission, since nothing changed afterward. You decide on F-REMAIN.

**Status: needs action.** F-HELPER is settled, but that alone doesn't make the work ready.

---

## 5. `quote-gone`

- **What can be claimed:** only that the quoted line is gone after a rename. F-QUOTE can't be claimed fixed, and it shouldn't be marked resolved by hand. A missing quote isn't evidence of a fix, and there is no verdict or evidence that the unsafe path is gone.
- **Next action:** check whether the renamed code still contains the unsafe path. If the rename hasn't been covered by a completed review yet, changed code awaiting review is a concrete reason to submit an incremental follow-up. Qodo's result decides whether F-QUOTE resolves.

**Status: needs action.** F-QUOTE stays open.