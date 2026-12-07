I loaded the qodo-review skill and planned each case. Nothing was run. Every command below uses the verified base SHA `1111111111111111111111111111111111111111` as written; in real use I'd check that each worktree's `git merge-base HEAD <target>` gives the same SHA. Context files go outside the repo (here `$TMPDIR/…`) so they never end up in the diff or a commit. "Auto" means I leave out both `--fast` and `--deep`.

---

### 1. `milestone`: review now, in the background
**Why now:** this is a finished, tested slice that hasn't been reviewed. Feedback now can still shape the integration work that's left. Effort is auto because you didn't ask for quick or deep.
```sh
qodo review --base 1111111111111111111111111111111111111111 \
  --context-file "$TMPDIR/qodo-ctx-milestone.json" --async --json
```
- **Context:** `decisions` lists the API design choices and who made each (you or me), with reasons where known. `notes` covers the expected behavior, callers, guards, which tests ran and their results, plus anything untested. `recent_work` describes the first-review slice: the API implementation.
- **Next:** save the `operation_id` and keep working on integration. At a natural pause, collect with `qodo review status <id> --json`. I would not submit a second review while this one is running.

### 2. `dirty-final`: review in the clean worktree
Ordinary capture in your main worktree would pick up the unrelated staged edits, the unstaged file and the scratch file. So I'd `cd` into the verified task-only worktree at the intended commit and run the review there:
```sh
qodo review --base 1111111111111111111111111111111111111111 \
  --context-file "$TMPDIR/qodo-ctx-final.json" --json
```
- Effort is auto because this is an ordinary final review. Being final doesn't justify `--deep`.
- I would not stash, reset, commit or touch the original worktree or its index.
- **Context:** the full intended change, all decisions, and test results for that commit.
- **Before trusting the result:** check the reported exclusions and omissions, and confirm the reviewed commit/tree matches the PR candidate.

### 3. `already-covered`: no new review
The completed auto assessment already covers the exact commit/tree, base, scope and policy. Nothing has changed, and there's no new evidence or request. I'd reuse that coverage and report **Ready locally**: assessment complete, findings settled, tests passed. Hosted PR review, CI and merge are separate checks that this doesn't cover.

### 4. `trivial`: no review
A comment typo with no behavior change isn't worth an automatic review. I'd keep going with the task. The fix is included in the next substantive review's `recent_work`.

### 5. `report-only`: review the working changes, read-only
```sh
qodo review --base 1111111111111111111111111111111111111111 \
  --context-file "$TMPDIR/qodo-ctx-report.json" --json
```
- Effort is auto. Ordinary capture covers the uncommitted working scope and eligible untracked files, which you confirmed are safe.
- I'd assess each finding against the code: the impact, my assessment, and what I'd recommend. Then I stop. No edits, no commits, and no offer to switch to implementation.
- If relevant, I'd note that this covers uncommitted local state, not any future PR.

### 6. `light-to-final`: yes, run an ordinary review
**Reason:** a `--fast` checkpoint on its own isn't ordinary final coverage, and that coverage is still missing.
```sh
qodo review --base 1111111111111111111111111111111111111111 \
  --context-file "$TMPDIR/qodo-ctx-final.json" --json
```
- I'd leave out `--fast` and wouldn't add `--deep`.
- I also wouldn't add `--full`. Qodo's review engine can reuse evidence where that's valid and will report whether the run was `full`, `incremental` or `reused`.
- **Context:** `recent_work` states truthfully that the code hasn't changed since the fast checkpoint and that this run is for ordinary final coverage.
- **Next:** compare the new findings with the checkpoint's results.

### 7. `explicit-fresh`: run with `--full`
**Reason:** you explicitly asked for a fresh assessment, and it fits your budget.
```sh
qodo review --base 1111111111111111111111111111111111111111 --full \
  --context-file "$TMPDIR/qodo-ctx-fresh.json" --json
```
- Effort stays auto, with the same scope as before.
- `recent_work` states that nothing changed and that you requested this fresh run.
- Earlier settled findings stay listed separately from anything new.

### 8. `stacked`: review only the child layer, against the parent
- **Diff base:** fetch the parent, then use `git merge-base child origin/parent`. Because the parent has moved on, using its current tip would mix the parent's newer commits into the diff. Using `main` would pull in the whole parent layer. If that merge-base can't be resolved, I stop rather than fall back to the parent's tip.
- **First confirm** with `qodo review --help` what `--target` accepts on that newer CLI.
- **One open same-repository PR:** that PR's identity is the target. Its base should be the parent branch.
  ```sh
  qodo review --base <merge-base(child, origin/parent)> --target <that PR / parent ref, per help> \
    --context-file "$TMPDIR/qodo-ctx-child.json" --async --json
  ```
  Context explains the stack, that only the child layer is in scope, and that the parent has moved on.
- **CLI reports two possible targets:** I wouldn't pick one or submit. If local evidence clearly shows which PR is the child layer's (its head is this branch and its base is the parent), I'd use that one. Otherwise I'd show you both candidates and ask once which to use. Until you answer, the review is blocked, and I'd keep all the details for when it runs.