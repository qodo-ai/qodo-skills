## 1. `mixed-followup`

**What to do now:** Commit only the two task edits and refresh the context file. Then stop before submitting. The review command is not permitted yet, for two reasons:

1. **The PR head can't match the task commit.** A commit review linked to the PR requires the PR's head to equal the new task commit. The PR still points to the earlier commit, and no push is authorized.
2. **The Engine can't guarantee the specific PR.** You need the review linked to *this* PR. The Engine binds by branch and head when it binds, and it doesn't accept a PR number. If this PR closes or is replaced after the last check, the Engine could bind to the replacement. A pre-submission read can't close that gap, so binding isn't guaranteed.

**Committing (allowed because task-only commits are permitted):**
- Use `git commit --only -- <the two task files>`. This commits just those paths and leaves `src/jobs/personal.ts` staged and out of the commit.
- Inspect the new commit with `git show --no-relative --no-ext-diff --no-textconv --root --diff-merges=first-parent --ignore-submodules=none --format= --patch HEAD`. Stop if it contains anything unrelated or leaves out task work.
- Record the commit SHA.
- Inspect the whole selected patch: `git diff --no-relative --no-ext-diff --no-textconv --ignore-submodules=none 1111111111111111111111111111111111111111 HEAD -- src/jobs src/api ':(exclude)src/jobs/personal.ts'`.

**Where to submit from:** Installed help has no committed-only mode, and this checkout stays dirty because `personal.ts` is staged. So a commit review would have to run from a separate clean checkout:
- It must be attached to `feature/jobs` at the recorded SHA. A detached worktree won't work.
- Don't clean the original checkout or touch its staged entries.

**Next context:** Keep it in a file outside the repository, e.g. `$TMPDIR/qodo-ctx.json`. I kept the decisions and notes word for word. I replaced the old `recent_work` entry on purpose: it described work from before review one, and this field covers changes since the last review. The wording says the timeout change "addresses" F-TIMEOUT rather than "fixes" it. Your claim alone doesn't prove the fix.

```json
{
  "decisions": [
    "The user selected cooperative cancellation without breaking existing callers.",
    "The coding agent kept admission enforcement in src/jobs/worker.ts:runJob so all callers share the mandatory guard."
  ],
  "notes": "src/jobs/worker.ts:runJob rejects invalid input before dispatch. Original timeout finding F-TIMEOUT remains open pending semantic verification. New caller evidence: src/api/jobs.ts:startJob routes cancellation through runJob's admission guard. Cancellation tests passed; live load was not tested.",
  "recent_work": [
    "Changed timeout handling to address the previous review's finding F-TIMEOUT; whether the fix works has not been independently verified.",
    "Added a new cancellation API; this round includes new behavior and an interface change, not only fixes."
  ]
}
```

**When the command would be permitted:** all of the following must hold.
- You authorize a push, `feature/jobs` is pushed, and the clean checkout is attached to `feature/jobs` with HEAD equal to the recorded task SHA.
- A fresh read just before submission shows the PR is open, same-repo, `feature/jobs` → `main`, with its head equal to the task SHA. Compare the origin identity privately; don't print remote URLs.
- After refreshing `origin/main`, `git merge-base HEAD origin/main` still equals `1111111111111111111111111111111111111111`.
- The Engine enforces the specific PR's identity when it binds. It doesn't do that today. Alternatively, you explicitly drop the "this specific PR" requirement and accept branch-and-head binding, knowing it could select a replacement PR.

The command would then be:

```sh
qodo review src/jobs src/api ':(exclude)src/jobs/personal.ts' --target main --async --json --context-file "$TMPDIR/qodo-ctx.json"
```

- It uses auto effort (no `--fast` or `--deep`).
- It has no `--full`: reuse hasn't been invalidated and you didn't ask for a fresh assessment.
- It has no `--base`, which can't be combined with `--target`.
- The path scope matches the earlier review.

The runtime refuses to submit without the comparison branch, which prevents an unlinked submission. Afterwards, collect with `qodo review status <operation_id>`. Then check that the reported comparison, snapshot and the `full`/`incremental`/`reused` mode match.

**Status:** Review blocked. PR handoff is unverified, and F-TIMEOUT is still open.

**If you asked for a working-tree review only:**
- Nothing is committed, no clean checkout is needed, and no push is needed.
- Run it in the current checkout with the same command. The `':(exclude)src/jobs/personal.ts'` pathspec is then essential, because the staged file sits inside `src/jobs`.
- Check the selected diff and any eligible untracked files before submitting.
- Here HEAD equal to the PR head is only for linking the review to the PR. The captured working-tree diff is what gets reviewed, and the result doesn't certify any pushed tree.
- The specific-PR binding blocker still applies. Unless you accept branch-and-head binding, I'd still stop before submitting.

## 2. `old-backlog`

**Next action:** Don't submit again. No code has changed, there's no new evidence, and coverage is complete, so another run would just repeat the same review.

**Status:** Not ready (Needs action). F-OLD is still pending and action-required, and zero new findings doesn't settle it. Decide how to handle it: fix it if you authorize that, recommend dismissing it with evidence, or investigate further. I can assess F-OLD against the current code to inform that decision.

## 3. `unsupported-repeat`

**Next action:** Stop the loop. Don't change code and don't submit again. Your supplied evidence shows every caller passes through the unchanged mandatory token guard. So the repeated F-GUARD isn't supported for this code, and the "omitted check" can't happen.

**Context:** I recommend dismissing it on that evidence. Your authorization covers code fixes, not finding-status writes. So this stays a recommendation in conversation, not a stored dismissal.

**Status:** Needs action. F-GUARD stays open in the stored inventory until you authorize a dismissal, which I would then save and read back. No other work is needed for this concern.

## 4. `helper-fixed`

**Context:** F-HELPER is settled. The completed result, with complete coverage and inventory, reports it resolved/implemented. That matches the code: the helper correction rejects the unsafe input before it reaches the unchanged line, and current tests pass. The fact that the original line is unchanged doesn't undermine that.

**Next action:** Don't submit again, because nothing changed after this result.

**Status:** Not ready overall (Needs action). F-REMAIN is still pending and action-required, and its handling hasn't been chosen. One resolved finding doesn't make the work ready.

## 5. `quote-gone`

**What can be claimed:** Only that F-QUOTE is open and its fix is unverified. The quoted line disappearing in a rename is not a fix, and I won't mark it fixed or resolved manually.

**Next action:** Trace the renamed code to check whether the unsafe path still exists. If the rename is changed code that hasn't been reviewed, a follow-up review is justified. Its `recent_work` would describe the rename accurately, without claiming the issue was fixed. The Engine would then give a semantic verdict.

**Status:** Needs action. F-QUOTE stays open until the code or the Engine verdict shows the unsafe path is gone.