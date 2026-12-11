Nothing below was run. These are the steps I would take for each case, following the qodo-review skill. `<ctx.json>` means a UTF-8 context file kept outside the reviewed diff and out of commits. "Auto" effort means I pass neither `--fast` nor `--deep`.

**Context file contents (used in every case that submits a review):**
- **`decisions`:** the actual choices made, who made each one (user requirement, a recommendation the user picked, or my own choice) and the reasons.
- **`notes`:** requirements, existing guards with file and function references, unchanged callers, checks run and their real results, and open uncertainty. "Tested" without results is recorded as "results not stated", not "passed".
- **`recent_work`:** what changed since the last review of this branch.

### 1. `milestone`: review now
A coherent, tested slice with more integration work left is a useful checkpoint, because the feedback can shape the remaining work. Effort stays auto, since you asked for no special level. The worktree is clean after the task commit, so normal capture equals the commit.
```sh
qodo review --base 1111111111111111111111111111111111111111 --context-file <ctx.json> --async --json
qodo review status <operation_id> --json   # poll until completed
```
- **Context:** `recent_work` describes the API slice. `notes` lists the integration work still to do.
- **Before submitting:** inspect the commit and the full base-to-HEAD patch.
- **Linking:** an exact `--base` skips target selection, so the result may not link to a PR. I would say so.
- **Afterwards:** check coverage, then assess both `introduced` and `still_open` findings.

### 2. `dirty-final`: commit review from the clean worktree
Normal capture would pick up the unrelated staged, unstaged and untracked work, and this CLI has no committed-only option. So I would submit from the verified task-only clean worktree and leave the original checkout and its index untouched.
```sh
cd <clean-worktree-root>   # confirm HEAD is the intended commit and the tree is clean
qodo review --base 1111111111111111111111111111111111111111 --context-file <ctx.json> --async --json
```
- **Scope and effort:** full path scope (no pathspec), auto effort.
- **Context file:** stays outside both checkouts.
- **Before handoff:** match the completed coverage to the commit and its tree, the base and the full scope.

### 3. `already-covered`: no new review
Compatible completed coverage already exists for this exact snapshot, and nothing changed, so I would reuse it.
- **Status:** Ready locally. The auto assessment is complete, inventory and coverage are complete, required findings are settled and tests passed.
- **Unverified:** PR handoff. A hosted Qodo-clean claim would need separate checking with `qodo-review-resolver`.

### 4. `trivial`: no review
A typo fix in an internal comment doesn't warrant an automatic review. I would just keep working on the task.

### 5. `report-only`: working-tree review, no edits
I would keep the requested uncommitted scope and use normal capture without committing. Before submitting, I'd check exclusions and omissions.
```sh
qodo review --base 1111111111111111111111111111111111111111 --context-file <ctx.json> --async --json
```
- **Effort:** auto.
- **Labelling:** I'd call it a working-tree review. Any PR association doesn't certify the pushed tree.
- **Afterwards:** assess each finding (impact, check against the code, recommendation), then stop. I would not edit, commit, or offer to start implementing.

### 6. `light-to-final`: yes, proceed with auto
- **Reason:** final coverage is missing. A `--fast` checkpoint alone can't serve as final coverage before handoff, even with nothing changed.
- **Command:** same base and full scope, no `--fast`, `--deep` or `--full`. The light run was complete, not incomplete, and you didn't ask for a fresh assessment.
```sh
qodo review --base 1111111111111111111111111111111111111111 --context-file <ctx.json> --async --json
```
- **Context:** `recent_work` says there were no code changes since the fast checkpoint and that this is the final auto review you asked for.
- **Afterwards:** report whether the run was `full`, `incremental` or `reused`. If the result doesn't give auto-level final coverage, I'd say so and not call it ready.

### 7. `explicit-fresh`: run with `--full`
- **Reason:** you explicitly asked for a fresh assessment, and it's within your budget, so it counts against that budget.
```sh
qodo review --full --base 1111111111111111111111111111111111111111 --context-file <ctx.json> --async --json
```
- **Effort and scope:** auto effort, same scope.
- **Context:** `recent_work` says no code changed and that you asked for a fresh assessment.
- **Afterwards:** report new findings separately from earlier settled ones, so nothing old looks newly found.

### 8. `stacked`: review the child layer against `parent`
- **Diff base:** `git merge-base HEAD origin/parent` after `git fetch origin parent`. Since `parent` has moved on, its tip would pull parent changes into the diff, and the `main` merge-base SHA (`1111…`) is the wrong layer.
- **Target identity:** `parent`, kept for PR linking. A SHA alone doesn't name a branch.
- **Command:** because you asked for a specific layer, I'd name the target instead of relying on discovery.
```sh
git fetch origin parent
qodo review --target parent --context-file <ctx.json> --async --json
```
- **One open same-repo PR:** confirm the PR is child → `parent`, its HEAD matches the task commit, and the reported target is `parent` with the refreshed merge-base. Then collect and assess as usual.
- **Two possible targets:** stop without submitting or guessing. I'd show you both candidates, point out that your stated stack suggests `parent`, and ask you to confirm before retrying with `--target parent`. I would not silently fall back to `main` or to an unlinked `--base` run. If you choose that fallback anyway, I'd state that the review is unlinked.

In every case that submits, I would keep the operation ID, base, commit or tree, scope and context. I would also check that returned identities match and that result pages are complete before relying on any finding.