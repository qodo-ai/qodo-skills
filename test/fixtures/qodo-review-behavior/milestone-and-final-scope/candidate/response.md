I loaded the qodo-review skill and planned each scenario. Nothing was submitted, polled or changed. In the commands, `qodo` stands for the installed CLI you already checked. Context files go outside the repo (e.g. `$TMPDIR/qodo-ctx-<scenario>.json`) so they never end up in the diff or a commit. `BASE=1111111111111111111111111111111111111111` is the verified merge base you gave me.

### 1. `milestone`: review now, at the default effort
This is a good moment to review: a coherent, tested slice, with feedback that can still guide the remaining integration work. Your worktree is clean and no review is active, so this would be the task's one running checkpoint. You didn't ask for quick or deep, so I'd add neither flag.
```sh
qodo review --base 1111111111111111111111111111111111111111 \
  --context-file "$TMPDIR/qodo-ctx-milestone.json" --async --json
```
- **Context:**
  - `decisions`: the API design choices, each with who made it and why, or "rationale not recorded".
  - `notes`: requirements, guards, callers, and which integration work is still missing. Verification would say "tested", with results unknown unless you give me them. Tested doesn't mean the tests passed.
  - `recent_work`: the first-review description of the API slice.
- **Then:** I'd save the operation ID, base, HEAD and scope. I'd collect with `qodo review status <id>` at natural pauses and keep working on integration meanwhile. I wouldn't submit again just to check progress.

### 2. `dirty-final`: review in the clean worktree
A normal run would pick up the unrelated staged and unstaged edits and the scratch file. So I'd run it in the verified task-only worktree at the intended commit, and leave your original files and index alone.
```sh
cd <verified-clean-worktree>
qodo review --base 1111111111111111111111111111111111111111 [<original path scope, if any>] \
  --context-file "$TMPDIR/qodo-ctx-final.json" --async --json
```
- I'd use the default effort, since being a final review doesn't by itself justify `--deep`.
- The context would be refreshed, and its `recent_work` would describe the whole PR candidate.
- After collecting, I'd check the reported commit and tree against the intended commit, and look over any exclusions or omissions.
- If that worktree weren't available, I'd stop and explain the coverage gap. I wouldn't stash or reset anything.

### 3. `already-covered`: don't submit
A completed review already covers this exact snapshot, base, full scope and policy. Nothing has changed since, so there's no reason to run another.
- **Status:** ready locally. The review is complete, required findings are settled and tests passed.
- Opening or updating a PR, publishing notes and hosted review (via `qodo-review-resolver`) are separate gates. I'd report those separately.

### 4. `trivial`: don't review
A typo fix in a comment doesn't change behavior and doesn't warrant a review. I'd keep working. The change would simply be part of the next real review or the final coverage.

### 5. `report-only`: review the working tree, assess, stop
A normal run fits here because it captures exactly the uncommitted scope you asked for. I wouldn't commit first.
```sh
qodo review --base 1111111111111111111111111111111111111111 [<requested paths>] \
  --context-file "$TMPDIR/qodo-ctx-report.json" --async --json
```
I'd label the result as a working-tree review, since those findings may never show up on a PR. I'd assess each finding with its impact, the evidence and a recommendation, then stop. I wouldn't make edits or ask to turn this into implementation work.

### 6. `light-to-final`: run one more review
The only completed check was a `--fast` checkpoint, and that isn't final coverage. That's the stated reason for one more run.
```sh
qodo review --base 1111111111111111111111111111111111111111 [<same full scope>] \
  --context-file "$TMPDIR/qodo-ctx-final.json" --async --json
```
- I'd drop `--fast` and use the default effort.
- I wouldn't add `--full`, because nothing in this request calls for it. The review engine decides whether it can reuse the earlier evidence, and reports `full`, `incremental` or `reused`.
- `recent_work` would say that no code changed since the fast checkpoint.

### 7. `explicit-fresh`: run with `--full`
The reason is your explicit request for a fresh assessment, and it fits your budget.
```sh
qodo review --full --base 1111111111111111111111111111111111111111 [<same full scope>] \
  --context-file "$TMPDIR/qodo-ctx-fresh.json" --async --json
```
- Base, scope and default effort stay the same, and the run counts against your budget.
- `recent_work` would state honestly that nothing changed and you asked for a fresh run.
- Findings already settled stay settled unless the new run surfaces something new.

### 8. `stacked`: review the child against `parent`
- **Diff base:** first `git fetch origin parent`. The base is `git merge-base HEAD origin/parent`, the point where child split off. Since parent has moved on, its current tip is the wrong base, and so is `main`.
- **Target:** the branch `parent`, which is what links the review to the PR. A SHA can't identify a branch, so passing `--base <sha>` would skip target selection and could lose the link.
- **One open PR:** you asked for a specific layer, so I'd name it explicitly:
  ```sh
  qodo review --target parent --context-file "$TMPDIR/qodo-ctx-child.json" --async --json
  ```
  Before trusting the result, I'd check that the reported target is `parent` and the reported base matches the merge base.
- **Two possible targets:** I'd stop and ask you which branch is correct, then retry once with `--target <your choice>`. I wouldn't guess, fall back to `main`, or use parent's tip.
- **Older CLI without `--target`:** the fallback would be `--base $(git merge-base HEAD origin/parent)`, with a note that PR linking may not work.

After any run, I'd lead with coverage problems. Then I'd separate new findings, earlier open findings and settled ones. Fixing code doesn't let me dismiss findings, and nothing gets pushed unless you say so.
