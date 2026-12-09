I loaded the qodo-review skill and planned each scenario. Nothing was submitted, polled or edited. Wherever I write `qodo`, I mean the installed CLI you already checked. Your identity check and `--help` output carry over, so I won't repeat them. `BASE=1111111111111111111111111111111111111111` is your verified merge-base.

For every submission, I'd write a fresh context file outside the repo (for example `$TMPDIR/qodo-ctx.json`) so it never ends up in the diff or a commit. It holds:
- **`decisions`:** what was chosen and why, and who chose it (you or me).
- **`notes`:** requirements, existing guards, callers that didn't change, which checks actually ran and their results, and what's still uncertain. "Tested" doesn't count as "passed" unless results show it.
- **`recent_work`:** what changed since the last review.

---

### 1. `milestone`: submit an auto checkpoint in the background
**Why:** a finished, tested slice whose feedback can still shape the integration work you have left. No review is running, and you didn't ask for a particular effort level.
```sh
qodo review --base 1111111111111111111111111111111111111111 \
  --context-file "$TMPDIR/qodo-ctx.json" --async --json
```
- **Scope:** your clean worktree after the task commit, so the default capture is exactly the slice.
- **Effort:** auto, meaning neither `--fast` nor `--deep`.
- **Context:** `recent_work` describes the API slice as new work for its first review. `notes` lists the test commands and their actual results, and says integration isn't done yet.
- **Afterwards:** keep the operation ID along with the base, commit/tree and scope. I'd carry on with the integration work and check results at natural pauses with `qodo review status <id> --json`. I wouldn't start a second review while this one runs.

### 2. `dirty-final`: review from the clean worktree
**Why:** a normal capture of your main worktree would pull in the unrelated staged edits, the unstaged file and the untracked scratch file. Help shows no option to collect committed changes only. So I'd run the review inside the verified task-only worktree at the intended commit:
```sh
cd /path/to/clean-task-worktree     # HEAD = intended commit, verified clean
qodo review --base 1111111111111111111111111111111111111111 \
  --context-file "$TMPDIR/qodo-ctx.json" --async --json
```
- **Your files:** I wouldn't run reset, stash or commit in the original worktree, and its index and files stay exactly as they are.
- **Context:** says this is the final review of the committed PR candidate and gives the commit SHA, the checks run and their results.
- **Before calling it final coverage:** I'd check the result's exclusions and omissions, and confirm the reviewed commit/tree matches the candidate.

### 3. `already-covered`: don't submit
Nothing has changed: same commit/tree, base, scope and policy, the assessment is complete, findings are settled and tests passed. Another review has no concrete reason. I'd hand over as **Ready locally** and cite the existing operation ID and its coverage. I'd note that this local result is separate from PR or hosted review status, CI and merge.

### 4. `trivial`: don't submit
Fixing a typo in an internal comment changes no behavior, and you didn't ask for a review. I'd keep working on the task. The change gets covered by whatever review happens at the next useful milestone or before handoff.

### 5. `report-only`: review without commits or edits
```sh
qodo review --base 1111111111111111111111111111111111111111 \
  --context-file "$TMPDIR/qodo-ctx.json" --async --json
```
- **Scope:** your working tree as it is, uncommitted and untracked files included, since you confirmed that scope is safe to collect. I create no commit.
- **Context:** says this is a report-only review of uncommitted work and states what was and wasn't tested.
- **Afterwards:** I'd assess each finding (impact, check against the code, recommendation) and stop. I wouldn't edit, offer to fix, or store any dismissals. I'd mention separately that this doesn't certify a future PR.

### 6. `light-to-final`: one auto review is needed
A `--fast` checkpoint on its own doesn't count as normal final coverage, and nothing else covers the snapshot. That missing final coverage is the reason to submit once more, with auto effort and no `--full`:
```sh
qodo review --base 1111111111111111111111111111111111111111 \
  --context-file "$TMPDIR/qodo-ctx.json" --async --json
```
- **Scope:** keep the same base and the full intended scope, with no path limits.
- **Context:** `recent_work` says the code hasn't changed since the fast checkpoint and this is the final review before handoff. `notes` keeps the checks and their results.
- **Reuse:** the service decides whether it can reuse the fast run's evidence. It reports `full`, `incremental` or `reused`, and I'd pass that on as it comes. I'd also carry over any findings still open from the fast run.

### 7. `explicit-fresh`: run with `--full` because you asked
The only reason to submit is that you explicitly asked for a fresh assessment, and it's within your budget. I'd say that's the reason before submitting.
```sh
qodo review --base 1111111111111111111111111111111111111111 \
  --context-file "$TMPDIR/qodo-ctx.json" --full --async --json
```
- **Unchanged:** effort stays auto, and base and scope stay the same.
- **Context:** `recent_work` says no code changed and this is a fresh assessment at your request.
- **Budget:** counts as one assessment against your budget. Status polls don't count.

### 8. `stacked`: child layer of `child → parent → main`
**Diff base:**
1. Fetch the parent.
2. Compute `git merge-base HEAD origin/parent`, the point where the child branched off the parent.
3. Pass that SHA as `--base`.

I wouldn't use main's merge-base, which would also pull in the parent's changes. I also wouldn't use the parent's current tip: it has moved on, so diffing against it would mix the parent's new commits into the child's review. If the merge-base can't be resolved, I stop.

**Command:** the `--target` flag isn't described in the skill, so I'd first read how `qodo review --help` defines it. Assuming it takes the PR's target branch:
```sh
CHILD_BASE="$(git merge-base HEAD origin/parent)" || exit 1
qodo review --base "$CHILD_BASE" --target <child-PR-target> \
  --context-file "$TMPDIR/qodo-ctx.json" --async --json
```
- **One open PR in the same repo:** the target identity is that PR's verified target branch, `parent`. I'd pass it explicitly. The context says this reviews only the child layer stacked on `parent`, and that the parent has moved ahead since the child branched off.
- **CLI reports two possible targets:** I wouldn't pick one, fall back to `main`, or use whichever is first. I'd stop and show you both candidates. I'd submit only once the target is clear from your answer or from verifying which PR this layer belongs to. Even then, `--base` stays the child-to-parent merge-base, because the diff base and the target are separate choices.