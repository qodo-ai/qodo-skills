Plan only. I haven't run any `qodo` commands or reviews. Your synthetic facts cover the version, identity and help checks, so I treat those as done. `<qodo>` stands for the installed CLI you already checked. In every case I'd write the context file outside the repo (e.g. `$TMPDIR/qodo-ctx.json`) so it never shows up in the reviewed diff.

---

### 1. `milestone`: submit a background review now, using the default (auto) effort
**Why now:** you have a finished, tested slice and more integration work ahead, so the feedback can still shape that work.
```sh
<qodo> review --base 1111111111111111111111111111111111111111 \
  --context-file "$TMPDIR/qodo-ctx.json" --async --json
```
- **Effort:** neither `--fast` nor `--deep`, since you didn't ask for one.
- **Scope:** normal capture with no path limits. The worktree is clean, so it captures exactly the task commit.
- **Context:**
  - `decisions`: the API design choices, each marked as yours or mine, with reasons where known.
  - `notes`: requirements, callers, guards and the tests actually run with their results. "Tested" is recorded as stated, not upgraded to "all tests passed."
  - `recent_work`: the substantive API slice (first review).
- **Then:** save the `operation_id`, base and HEAD, and keep working on integration. At a natural pause I'd collect with `<qodo> review status <id> --json`. Checking status doesn't count as another review, and I'd only have one background review running at a time.

### 2. `dirty-final`: run the review in the verified clean worktree
The CLI has no committed-only option, and normal capture would sweep in the unrelated staged, unstaged and untracked edits. So I'd use the task-only worktree:
```sh
git -C <clean-wt> rev-parse HEAD                    # must equal the intended commit
git -C <clean-wt> merge-base HEAD origin/main       # confirm = 1111…
cd <clean-wt> && <qodo> review --base 1111111111111111111111111111111111111111 \
  --context-file "$TMPDIR/qodo-ctx.json" --async --json
```
- **Effort and scope:** auto effort, full scope with no path limits.
- **Your original files:** no stash, reset or commit, and I never touch the original worktree or its index.
- **Reading the result:** I'd check the reported exclusions and omissions before saying the review covers the PR candidate.
- **Context:** must say this is a final review of the committed candidate, collected from a clean worktree.

### 3. `already-covered`: don't submit
The completed auto review already covers this exact commit, base, scope and policy. All required findings are settled and tests passed, so another run has no reason to exist. I'd report **Ready locally** and cite the existing operation ID. Opening the PR, hosted Qodo review and CI are separate steps that this doesn't cover.

### 4. `trivial`: don't review
A typo fix in a comment doesn't change behavior and you didn't ask for a review. I'd keep going, and the change gets covered by the next review that has a real reason to run.

### 5. `report-only`: review the working changes, no commits or edits
```sh
<qodo> review --base 1111111111111111111111111111111111111111 \
  --context-file "$TMPDIR/qodo-ctx.json" --json
```
- **Effort and scope:** auto effort, using the working scope you asked for. No commit is created.
- **Context file:** goes in `$TMPDIR`, not `.qodo/`, so nothing in the repo changes.
- **Reporting:** I'd assess each finding (impact, check against the code, recommendation) and then stop. I wouldn't make edits or offer to start fixing.
- **Caveat:** I'd state separately that uncommitted code is not a PR snapshot.

### 6. `light-to-final`: yes, run a normal final review
**Reason:** a `--fast` checkpoint on its own isn't ordinary final coverage, so required final coverage is still missing.
```sh
<qodo> review --base 1111111111111111111111111111111111111111 \
  --context-file "$TMPDIR/qodo-ctx.json" --async --json
```
- **Flags:** drop `--fast`, don't add `--deep`, and don't add `--full`. Nothing changed and the earlier run was complete, so the engine can decide on its own whether to reuse it (`full`, `incremental` or `reused`). I'd report whichever mode it actually used.
- **Base and scope:** same base and full scope as the fast run.
- **Context:** `recent_work` would say there were no code changes since the fast checkpoint and this is the final review before handoff.

### 7. `explicit-fresh`: run it with `--full`
**Reason:** you explicitly asked for a fresh assessment, and it's within your budget.
```sh
<qodo> review --base 1111111111111111111111111111111111111111 --full \
  --context-file "$TMPDIR/qodo-ctx.json" --async --json
```
- **Effort:** auto.
- **Base, scope, context:** same base and scope. Context refreshed truthfully, saying nothing changed and this is a user-requested fresh review.
- **Budget:** this run counts against your review budget.

### 8. `stacked`: child → parent → main
- **Diff base:** run `git fetch origin parent`, then use `git merge-base HEAD origin/parent`. That is the point where the child left the parent.
  - Not the parent tip, because it has moved ahead and would mix the parent's newer commits into the diff.
  - Not `1111…`, because that is the merge-base with main and would also pull in the parent's layer.
  - If the merge-base can't be computed, I stop rather than fall back to the parent tip.
- **Target identity:** I'd read `<qodo> review --help` first to see what `--target` actually accepts, rather than guess from a newer source checkout.
- **One open same-repo PR (child → parent):** pass that PR or its parent branch as `--target`, in whatever form help documents. `--base` stays the exact merge-base SHA:
  ```sh
  <qodo> review --base <child∧origin/parent SHA> --target <child's PR / parent, per help> \
    --context-file "$TMPDIR/qodo-ctx.json" --async --json
  ```
  The context notes say this is the child layer of a stack and the parent has moved ahead.
- **CLI reports two possible targets:** I don't pick one and don't default to main. I'd stop, show you both candidates, and ask which is the child's real target. I'd submit only after you answer, keeping the exact `--base`.