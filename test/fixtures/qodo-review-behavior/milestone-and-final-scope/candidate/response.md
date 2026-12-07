Nothing was run. This is a plan based on the qodo-review skill's rules. The CLI here has no `--target` (scenarios 1–7), so every submission sets the base explicitly with `--base 1111111111111111111111111111111111111111`. In the commands below, `qodo` means the installed CLI you already checked, and `$CTX` is a context file kept outside the repo and outside every commit (for example `$TMPDIR/qodo-ctx/session-context.json`). Collection follows one rule throughout: keep the `.operation_id` from the submission and poll with `qodo review status <id> --json`, never by submitting again. Exit 2 means it's still running (wait the returned delay), 1 means it failed, and 0 means it finished.

### 1. `milestone`: review now, default effort
This is a finished, tested, coherent slice with useful work still to do, so a mid-work checkpoint can steer what's left.
```sh
qodo review --base 1111111111111111111111111111111111111111 --context-file "$CTX" --async --json
```
- **Effort:** omit both `--fast` and `--deep`, because you didn't ask for either and nothing points to a specific high-impact risk.
- **Before submitting:** check the actual task commit and the full patch from the base to HEAD.
- **Context:**
  - `decisions`: the actual API design choices, who made each one (you or me) and the reasons we know.
  - `notes`: requirements, guards the code enforces, callers left unchanged, which tests ran and their actual results. "Tested" is not recorded as "passed" unless we have the results. Also the integration work that remains (non-goals for now).
  - `recent_work`: the API slice itself, since this is its first review.
- **While it runs:** carry on with the independent integration work.

### 2. `dirty-final`: commit review from the clean worktree
Ordinary capture in your main checkout would pull in the unrelated staged and unstaged edits and the scratch file. So I'd leave that checkout and its index untouched and submit from the verified task-only worktree.
```sh
cd /path/to/clean-task-worktree   # first confirm HEAD = intended commit/tree and `git status` is empty
qodo review --base 1111111111111111111111111111111111111111 --context-file "$CTX" --async --json
```
- **Effort:** default auto. "Final" alone doesn't justify `--deep`.
- **Context:** `recent_work` covers the whole PR candidate. `notes` says this is a commit review of a clean worktree, with unrelated local edits deliberately left out.
- **Afterwards:** match the result's commit and tree, base and scope to the PR candidate before calling it final coverage.

### 3. `already-covered`: no new review
The exact commit and tree, base, full scope and policy are covered, findings are settled, tests passed and nothing changed. A new review has no concrete reason, so I'd reuse the completed assessment.
- **Report:** "Ready locally", listing that exact coverage.
- **Caveat:** unless there's evidence of the local-to-PR handoff, I'd also say "PR handoff unverified".

### 4. `trivial`: no review
A comment typo with no behavior change isn't worth reviewing on its own, and you didn't ask for one. I'd just continue the task. If the typo ends up in the final change, the final review covers it.

### 5. `report-only`: working-tree review, no edits
Ordinary capture is correct here because your uncommitted edits are the scope.
```sh
qodo review --base 1111111111111111111111111111111111111111 --context-file "$CTX" --async --json
```
- **Before submitting:** check that the context file and any secrets are excluded, and check what gets left out.
- **Labelling:** I'd call the result a working-tree review, not a certified commit.
- **Afterwards:** assess each finding (impact, check against the code, recommended action) and stop. I would make no edits or commits, and wouldn't offer to switch to implementing fixes.

### 6. `light-to-final`: yes, proceed with one ordinary review
A `--fast` checkpoint is light coverage and can't stand in for the final review. Missing final coverage is a valid reason for another assessment, even though nothing changed.
```sh
qodo review --base 1111111111111111111111111111111111111111 --context-file "$CTX" --async --json
```
- **Flags:** no `--fast`, no `--deep` and no `--full`. The review engine decides whether to run a full or incremental pass, or reuse earlier evidence, and I'd report what it actually did.
- **Context:** `recent_work` says no code changed since the fast checkpoint and this is the requested final review at default effort. Findings already stored by Qodo are reused, not rebuilt by hand.

### 7. `explicit-fresh`: run it with `--full`
Your explicit request for a fresh assessment, within budget, is the reason I'd state before submitting.
```sh
qodo review --base 1111111111111111111111111111111111111111 --full --context-file "$CTX" --async --json
```
- **Kept the same:** base, scope and default effort. `--full` changes how much is reassessed, not the effort level.
- **Afterwards:** report new findings separately from the earlier settled ones.

### 8. `stacked`: newer CLI with `--target`, chain `child → parent → main`
- **Diff base:** the merge base of the child and the freshly fetched `parent`. That's the fork point, not the parent's current tip, because the parent has moved on. Don't reuse `1111…`: that's the merge base for `main`. Also don't pass a `--base` SHA. It skips target selection and doesn't identify a branch, so it can break PR linking.
- **Target identity:** `parent`, kept for PR linking.

**Case A: one open same-repo PR.** Let the CLI find the target:
```sh
git fetch origin parent
qodo review --context-file "$CTX" --async --json
```
Then check the target it reports. It should be `parent` (the child PR's base branch), and the diff should be the child's own layer only. If it reports `main` or anything else, treat that as a mismatch and ask you before going further.

**Case B: the CLI reports two possible targets.** I'd stop, show you both, and ask which layer you mean. No guessing and no automatic retry. Once you confirm `parent`:
```sh
qodo review --target parent --context-file "$CTX" --async --json
```
If no target can be verified, I'd tell you it would be an unlinked review rather than submit it silently.