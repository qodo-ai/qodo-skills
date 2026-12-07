Below is what I would do for each case. Nothing was run. Each command uses the merge-base SHA you gave me (`1111111111111111111111111111111111111111`) as the literal `--base`. Context files go in a temp directory outside the repo so they never land in the reviewed diff or a commit.

### 1. `milestone`: submit one checkpoint in the background, then keep working
This is a good time to review: the slice is coherent and tested, and the feedback can still shape the integration work. Use the default auto effort (no `--fast` or `--deep`, since you didn't ask for either). No path limits.
```sh
qodo review --base 1111111111111111111111111111111111111111 \
  --context-file "$TMPDIR/qodo-ctx/milestone.json" --async --json
```
- **Context:** `decisions` lists the API design choices and who made each (you or me). `notes` covers the expected behaviour, callers, guards, which tests ran and their actual results, and what is still untested. `recent_work` says this is the first review of the API slice and is new behaviour, not fixes.
- **Next:** save the operation ID with the base, commit and context. Carry on with the integration work. At a natural pause, collect with `qodo review status <id> --json` and never resubmit just to check progress. Only one checkpoint stays active at a time.

### 2. `dirty-final`: review from the clean task-only worktree
Ordinary capture would pull in the unrelated staged, unstaged and untracked work. Help shows no committed-only option, so I'd use the verified clean worktree. I would not reset, stash or commit anything in your original worktree, and I would leave the index alone.
```sh
cd <clean-task-worktree>
git rev-parse HEAD                                   # must equal the intended commit
git merge-base HEAD origin/main                      # must equal 1111…; stop if it differs
git status --porcelain                               # must be empty
qodo review --base 1111111111111111111111111111111111111111 \
  --context-file "$TMPDIR/qodo-ctx/final.json" --async --json
```
Auto effort, full scope. The context describes the whole PR candidate and its test evidence. I'd report the result as covering that commit only, not your dirty original worktree.

### 3. `already-covered`: don't submit
There's no reason for another assessment: nothing changed, there's no new evidence and you didn't ask for a fresh one. I'd report **Ready locally**: the exact commit, base and full scope have a completed assessment, required findings are settled and tests passed. The PR, hosted review, CI and merge are separate gates.

### 4. `trivial`: no review
A typo fix in an internal comment doesn't change behaviour, and you didn't ask for a review. I'd keep working. The edit will be covered by the final review of the full change later.

### 5. `report-only`: review the working tree, no commits
```sh
qodo review --base 1111111111111111111111111111111111111111 \
  --context-file "$TMPDIR/qodo-ctx/report.json" --async --json
```
Ordinary capture of the scope you asked for, auto effort. The context file stays outside the repo, so I don't add a `.qodo/` file or change any exclude settings. Afterwards I'd assess each finding and stop: no edits, no offer to start fixing. I'd mention separately that this covers uncommitted working state, not a PR candidate.

### 6. `light-to-final`: yes, run one more review
The concrete reason is that a `--fast` checkpoint doesn't count as ordinary final coverage. I'd name that before submitting.
```sh
qodo review --base 1111111111111111111111111111111111111111 \
  --context-file "$TMPDIR/qodo-ctx/final.json" --async --json
```
- Leave out `--fast`, and don't add `--full` either: that one is for a requested fresh review or an incomplete previous one.
- Keep the same base and full scope.
- `recent_work` says "no code changes since the `--fast` checkpoint; requesting ordinary final coverage."
- The Qodo service decides whether to reuse earlier evidence. I'd report whether it ran a full, incremental or reused review, and then go through the whole finding list, including findings still open from before.

### 7. `explicit-fresh`: run with `--full`, because you asked
```sh
qodo review --base 1111111111111111111111111111111111111111 --full \
  --context-file "$TMPDIR/qodo-ctx/fresh.json" --async --json
```
Auto effort, same full scope. `recent_work` states that nothing changed and that you requested a fresh assessment. It counts against your review budget. Settled findings from the earlier review stay reported separately from anything new.

### 8. `stacked`: child layer of `child → parent → main`
- **Diff base:** compare against the parent, not main: `git fetch origin parent` then `git merge-base HEAD origin/parent`. Because the parent has moved on since the child branched, that gives the original fork point, so the diff is just the child layer without the parent's newer commits. I'd pass that SHA literally to `--base`, never the tip of `origin/parent`. If the merge-base can't be found, I'd stop.
- **Help first:** I'd run `qodo review --help` on that CLI and use `--target` exactly as it's documented there, without assuming more.
- **One open same-repo PR:** the target is that PR, whose base branch is `parent`. I'd check its base branch matches the `--base` I computed, then submit:
  ```sh
  qodo review --base <child-vs-parent-merge-base> --target <that PR, in the form help documents> \
    --context-file "$TMPDIR/qodo-ctx/child.json" --async --json
  ```
  The context notes that this is the child layer of a stack and that the parent has its own changes outside this scope.
- **CLI reports two possible targets:** I wouldn't guess, wouldn't fall back to `main`, and wouldn't take the first one. I'd show you both and ask which is the child-layer target. Once you choose, I'd submit once with the same base, scope, context and effort. If you can't tell yet, I'd report the review as blocked because the target is ambiguous.
