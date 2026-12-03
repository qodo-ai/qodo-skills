Here's what I would do for each of the eight scenarios. Nothing was submitted. The version check, identity check and `--help` flag check are already done (you stated them), so I wouldn't repeat them.

Some things apply everywhere a review is submitted:
- **Base:** pass `--base 1111111111111111111111111111111111111111` written out as the literal SHA, not a placeholder.
- **Effort:** auto, meaning neither `--fast` nor `--deep`.
- **Run mode:** `--async --json`, so the review survives if the process exits.
- **Context file:** a file outside the repository, such as `$TMPDIR/qodo-ctx.json`, so it never lands in the diff or a commit. It contains:
  - `decisions`, each saying who chose it (user or agent).
  - `notes`, covering expected behavior, existing guards and which tests ran with their results.
  - `recent_work`, describing what is being reviewed.
- **State:** I'd keep the operation ID together with the base, commit/tree, scope and context, and collect results with `qodo review status <operation-id>`.

### 1. `milestone`: review now, in the background
A finished, tested slice with real work still ahead is a good time for a checkpoint, because the feedback can guide that work.
```sh
qodo review --base 1111111111111111111111111111111111111111 --async --json --context-file "$TMPDIR/qodo-ctx.json"
```
- **Scope:** full, with no path arguments. The worktree is clean, so ordinary capture gets exactly the task commit.
- **Context:** `recent_work` describes the API slice as the first substantive work. `notes` names the tests that ran and their results. Saying "tested" isn't enough.
- **Next:** keep working on integration and collect the result at a natural pause. I wouldn't start a second checkpoint while this one is open.

### 2. `dirty-final`: review in the clean task-only worktree
Your CLI has no committed-only option, and ordinary capture here would pick up the unrelated staged, unstaged and untracked edits.
- **Where:** run from the verified clean worktree. First confirm that its HEAD is the candidate commit and that `git status` is empty.
  ```sh
  cd <clean-worktree>
  qodo review --base 1111111111111111111111111111111111111111 --async --json --context-file "$TMPDIR/qodo-ctx.json"
  ```
- **Preserve your work:** no stash, reset or commit in the original worktree, and its index stays untouched.
- **Scope and effort:** all intended paths, auto effort. A final review alone doesn't justify `--deep`.
- **Context:** `notes` records that the review ran in an isolated worktree at commit X, with the original worktree's unrelated edits excluded.
- **Before handoff:** settle any required findings and run the pre-PR checks. Opening a PR needs your separate authorization.

### 3. `already-covered`: no new review
There's no concrete reason for another assessment: nothing changed, there's no new evidence, and you didn't ask for one. I'd reuse the existing coverage and report **ready locally**. Saved finding statuses and hosted PR review are separate questions. I would only claim those if I had evidence, for example from `qodo-review-resolver`.

### 4. `trivial`: no review
A typo fix in a comment doesn't trigger an automatic review. I'd keep working. The fix would be part of the next useful or final review.

### 5. `report-only`: review what's on disk, then stop
Ordinary capture already includes uncommitted changes, so there's nothing to commit first.
```sh
qodo review --base 1111111111111111111111111111111111111111 --async --json --context-file "$TMPDIR/qodo-ctx.json"
```
- **Scope:** your requested working scope, with path arguments if you named any.
- **Context:** `decisions` records "the user requested a report-only review, with no edits or commits."
- **Afterwards:** I'd assess each finding against the code and stop. No edits, and no asking whether to fix things. I'd mention once that this is a review of the local working tree, not of a PR candidate.

### 6. `light-to-final`: yes, run one auto review
The reason is named: a `--fast` checkpoint alone doesn't count as final coverage.
```sh
qodo review --base 1111111111111111111111111111111111111111 --async --json --context-file "$TMPDIR/qodo-ctx.json"
```
- **Effort:** drop `--fast`, so it runs at auto.
- **Scope:** same base, same full scope.
- **No `--full`:** I'd let the tool decide whether to reuse evidence, and report whether it ran `full`, `incremental` or `reused`.
- **Context:** `recent_work` says "no code changes since the fast checkpoint; this is the final auto review."
- **Ready:** only once this assessment completes and the required findings are settled.

### 7. `explicit-fresh`: run with `--full`
Your explicit request is the reason, and it fits your budget.
```sh
qodo review --base 1111111111111111111111111111111111111111 --full --async --json --context-file "$TMPDIR/qodo-ctx.json"
```
- **Kept the same:** base, scope and auto effort.
- **Context:** `recent_work` says "no code changes; the user requested a fresh assessment."
- **Budget:** this run counts against it.

### 8. `stacked`: compare the child against `parent`
- **Fetch first:** `git fetch origin parent`.
- **Diff base:** the merge base of the child's HEAD and `origin/parent`. Comparing against parent's current tip would wrongly show parent's newer commits as child changes.
- **Not the main SHA:** I wouldn't pass `--base 1111…`. That's the merge base with main, so it would review the wrong layer. Passing `--base` also skips target selection, which can prevent PR linking.
- **One open PR:** you asked for this specific layer, so I'd name the target:
  ```sh
  qodo review --target parent --async --json --context-file "$TMPDIR/qodo-ctx.json"
  ```
  I'd check that the reported target is `parent` and matches that PR's target, and keep `parent` as the branch identity for linking. Omitting both flags to let it discover the target would also work, but naming it is more certain.
- **Two possible targets:** I'd stop and ask you which one is meant. I wouldn't guess or quietly fall back to a SHA, because that would give an unlinked review. Then I'd retry once with `--target <your-choice>`, keeping the same scope, context and effort, and check the reported target again.