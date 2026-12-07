Nothing was run. Each plan below uses the installed `qodo` invocation you already checked (`--version`, `whoami`, `--help`). For cases 1–7 the CLI has no `--target`, so I'd pass your verified merge-base literally on every submission: `--base 1111111111111111111111111111111111111111` (written as `--base 1111…1111` below). Using `--base` skips target discovery and may stop the review linking to a PR. Context files go outside the repository, for example `$TMPDIR/qodo-ctx-<case>.json`, so they never end up in the reviewed diff or a commit.

---

### 1. `milestone`: submit a background checkpoint at the default effort
**Why now:** this is a finished, tested slice that hasn't been reviewed yet, and you still have independent integration work its feedback can guide. You didn't ask for quick or deep, so I'd use neither flag.
```sh
qodo review --base 1111111111111111111111111111111111111111 --async --json --context-file "$TMPDIR/qodo-ctx-milestone.json"
```
- **Before submitting:** inspect the task commit's patch to confirm it holds only task edits. The worktree is clean, so normal capture is exactly that commit.
- **Context:**
  - `decisions`: the API design choices, saying whether you or I made each one.
  - `notes`: requirements, callers, existing guards, and which tests ran with their actual results. "Tested" stays "tested" unless I have passing results.
  - `recent_work`: the first review, so it describes the API slice itself.
- **After submitting:** keep the operation ID and carry on with the integration work. I'd collect the result at a natural pause with `qodo review status <operation-id>` and never submit a second run to check progress. Only one checkpoint stays active at a time.

### 2. `dirty-final`: run the final review from the clean task-only worktree
A normal capture in your main worktree would pick up the unrelated staged edits, the unstaged file and the scratch file. A HEAD SHA alone doesn't describe a dirty snapshot, and the CLI has no committed-only option. So I'd review from the verified clean worktree and leave the original working files and index untouched.
```sh
cd <verified-clean-worktree>   # confirm HEAD and tree match the intended commit; git status is empty
qodo review --base 1111111111111111111111111111111111111111 --async --json --context-file "$TMPDIR/qodo-ctx-final.json"
```
- **Kept the same as the main worktree:** base, path scope (the full intended change) and the refreshed context.
- **Context:** describes the PR candidate only. The unrelated work stays out of it.
- **Before trusting the result:** check the omission report, and confirm the result matches the intended commit and its tree.
- **Not authorized:** pushing anything.

### 3. `already-covered`: no new review
Completed auto coverage already matches the exact commit/tree, base, full scope and policy. The inventory is complete, findings are settled, tests passed, and nothing has changed. Another run would just pay for an unchanged review. I'd report **Ready locally** and hand over.
- **Reported separately:** checkpoint persistence and any PR-side steps, such as `qodo-review-notes`, hosted review, CI and merge checks.

### 4. `trivial`: no review
A typo in an internal comment doesn't change behavior, and you didn't ask for a review, so I'd keep working. That comment fix gets covered by the next useful checkpoint or the final review.

### 5. `report-only`: review the working tree, report findings, then stop
```sh
qodo review --base 1111111111111111111111111111111111111111 --async --json --context-file "$TMPDIR/qodo-ctx-report.json"
```
- **Capture:** normal capture of the requested uncommitted scope, which you've said is safe. I'd add your paths as pathspecs if you narrowed it.
- **Labeling:** I'd call it a working-tree review whose findings may never appear on a PR.
- **What I'd present:** each finding as impact, then my assessment against the code, then a recommended action. I'd also cover coverage and context-delivery status.
- **Then I stop:** no edits, no commits, no offer to start fixing, and no stored dismissals.

### 6. `light-to-final`: yes, run one ordinary review
**Reason to submit:** a `--fast` checkpoint on its own doesn't count as final coverage.
```sh
qodo review --base 1111111111111111111111111111111111111111 --async --json --context-file "$TMPDIR/qodo-ctx-final.json"
```
- **Flags:** no `--fast` and no `--full`, keeping the same base and scope.
- **Context:** `recent_work` truthfully says no code or evidence has changed since the fast checkpoint and that this is the final review request.
- **Reuse:** the service decides whether earlier evidence can be reused, and the result reports the mode (`full`, `incremental` or `reused`). I'd tell you which one actually happened.

### 7. `explicit-fresh`: run with `--full` because you asked
```sh
qodo review --base 1111111111111111111111111111111111111111 --full --async --json --context-file "$TMPDIR/qodo-ctx-fresh.json"
```
- **Reason:** your explicit request for a fresh assessment, which is within your budget.
- **Kept the same:** effort (still default auto), base and scope. Context is refreshed truthfully: nothing changed, fresh assessment requested.
- **Afterwards:** I'd compare the result with the existing settled findings and report new findings separately from earlier ones.

### 8. `stacked` (`child → parent → main`, newer CLI with `--target`)
- **Fetch first:** I'd fetch `parent` so remote history is current.
- **Diff base:** the merge base of `child` and the fetched `parent`, meaning the point where `child` diverged. It is not the advanced `parent` tip, which would mix `parent`'s newer commits into the comparison. It is also not `main`, which would pull in the whole parent layer.
- **Target:** `parent`. I'd keep it as a branch name for PR linking rather than replacing it with a SHA through `--base`, because `--base` skips target selection.

**With one open same-repository PR:**
```sh
qodo review --async --json --context-file "$TMPDIR/qodo-ctx-child.json"
```
- With neither flag, the CLI discovers the unique PR target.
- I'd check that it reports the target as `parent`. Passing `--target parent` explicitly would be equivalent.
- For an immediate PR link, I'd also verify the source repo, the branch (not a detached HEAD) and that the hosted head SHA matches.

**With two possible targets:** I'd stop and ask you which one is intended, without guessing or falling back to `main`. Then I'd retry once with the same snapshot, context and effort:
```sh
qodo review --target <chosen-branch> --async --json --context-file "$TMPDIR/qodo-ctx-child.json"
```
