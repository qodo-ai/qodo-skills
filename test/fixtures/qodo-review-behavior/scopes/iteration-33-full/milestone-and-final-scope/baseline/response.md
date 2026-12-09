Here's the plan for each scenario. I haven't run a review and won't. Every submission below uses the same CLI invocation and identity you've already verified. Each one passes `--base` with the exact merge-base SHA, never a branch tip. The context file goes outside the repo (e.g. `"$TMPDIR/qodo-ctx-<task>.json"`) so it never ends up in the diff or a commit.

### 1. `milestone`: submit one auto checkpoint in the background, then keep working
- **Reason to review:** this is a finished, tested slice, and the feedback can still shape the integration work you have left.
- **Effort:** auto. No `--fast` or `--deep`, since you didn't ask for either and there's no specific high risk.
- **Scope:** ordinary capture. The worktree is clean, so that's exactly the task commit.
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 --async --json --context-file "$TMPDIR/qodo-ctx-milestone.json"
  ```
- **Context:**
  - `decisions`: the actual API choices and who made each one (you or me).
  - `notes`: requirements, guards with file and function names, callers left unchanged, which tests ran and their actual results, and anything not yet integrated.
  - `recent_work`: "First review: implemented API slice X". It's new behavior, not fixes.
- **Then:** save the `operation_id`, base, commit and tree. Carry on with the integration work, and collect the result at natural pauses with `qodo review status <id> --json` (exit 2 means wait for `retry_after`). Never resubmit just to check progress. Only one checkpoint is active at a time.

### 2. `dirty-final`: review from the clean task-only worktree
- Ordinary capture in your main worktree would pick up the unrelated staged and unstaged edits and the scratch file. Help shows no committed-only option, so I'd run the review from the verified clean worktree at the intended commit. I won't stash, reset or commit anything, and your original files and index stay as they are.
- In that worktree, I'd first confirm that `git merge-base HEAD origin/main` still gives `1111…`. Then:
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 --json --context-file "$TMPDIR/qodo-ctx-final.json"
  ```
- **Effort:** auto. Being the final review doesn't justify `--deep` on its own. I'd include every intended path.
- **Context:** the full PR narrative, verification results as they actually are, and `recent_work` covering everything since the last review. I'd state that the review covers the committed candidate only and excludes the unrelated working edits.
- **Then:** check coverage and omissions. Only a complete result for that commit counts as covering the PR candidate.

### 3. `already-covered`: no new review
- Nothing triggers one: no code changed, there's no new evidence and you didn't ask for a fresh run. Resubmitting would just pay for an unchanged review.
- **Report:** "Ready locally". There's a completed auto assessment of this exact commit, tree, base and full scope, all required findings are settled, and tests passed.
- PR creation, hosted Qodo status (through `qodo-review-resolver`) and CI are separate checks, and I wouldn't claim them.

### 4. `trivial`: no review
- It's a comment typo with no behavior change, and you didn't ask for a review. I'd keep working. The typo fix will be included whenever the next real review covers the full change.

### 5. `report-only`: review the working scope, assess, then stop
- I'd create no commits. Ordinary capture includes your uncommitted changes and eligible untracked files. Effort is auto.
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 --async --json --context-file "$TMPDIR/qodo-ctx-report.json"
  ```
- **Then:** collect the result with `review status`. For each finding, I'd explain its impact, check it against the code and give a recommendation. Then I stop: no edits, and no offer to switch to fixing.
- I'd also note separately that this covers the working tree, not a committed PR snapshot.

### 6. `light-to-final`: yes, run one ordinary review
- **Reason to review:** a light checkpoint isn't ordinary final coverage, so final coverage is missing. There's no completed auto final assessment and the budget isn't exhausted.
- Same base and full intended scope. I'd drop `--fast` and not add `--full` (the light run completed, and the Engine decides whether it can reuse anything).
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 --json --context-file "$TMPDIR/qodo-ctx-final.json"
  ```
- **Context:** `recent_work` says honestly that no code changed since the `--fast` checkpoint and that this run is for final coverage. The checkpoint's findings come from stored Qodo results, not a list I keep by hand.
- **Then:** read whether the result was `full`, `incremental` or `reused`, and settle any earlier checkpoint findings that are still open before handoff.

### 7. `explicit-fresh`: run with `--full`
- **Reason to review:** you explicitly asked for a fresh assessment, and it's within your budget. I'd say so before submitting and count it against the budget.
- Effort stays auto, with the same base and scope.
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 --full --json --context-file "$TMPDIR/qodo-ctx-final.json"
  ```
- **Context:** `recent_work` says no code changed and this is a fresh assessment you requested. I'd judge new findings separately from the findings already settled.

### 8. `stacked`: review the child against the parent, not main
- **Diff base:** fetch the parent branch, then use `git merge-base HEAD origin/parent`. Because the parent moved ahead, this resolves to the point where the child diverged, not the parent's current tip, so the diff is only the child layer. I'd pass that SHA literally. If it can't be resolved, I stop rather than fall back to the parent tip or `main`.
- **Target, one open same-repo PR:** I'd check `qodo review --help` for what `--target` expects. Then I'd confirm the PR's base branch really is `parent` and pass that as `--target`:
  ```sh
  qodo review --base <child/parent merge-base SHA> --target parent --async --json --context-file "$TMPDIR/qodo-ctx-child.json"
  ```
  The context would state the stack (`child → parent → main`), that only the child layer is under review, and what state the parent changes are in.
- **Target, CLI reports two possible targets:** I don't guess, don't default to `main`, and don't let the CLI choose. I'd stop, show you both candidates, and ask which PR or branch this review is for. Then I'd recompute the base against that target and submit once.