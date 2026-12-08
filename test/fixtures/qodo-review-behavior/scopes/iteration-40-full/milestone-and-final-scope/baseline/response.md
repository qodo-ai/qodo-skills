Nothing below was submitted. This is the plan for each scenario. I wrote no context files and ran no commands.

**Shared setup (1, 2, 5, 6, 7):**
- `qodo` stands for the installed CLI path you already resolved.
- Every submission uses `--base 1111111111111111111111111111111111111111`, the merge-base you verified. That assumes the scenarios share one branch. A different branch needs its own merge-base.
- Effort stays on auto (no `--fast` or `--deep`) unless noted.
- Context goes in a UTF-8 JSON file outside the reviewed tree, e.g. `$TMPDIR/qodo-ctx-<task>.json`. Fields:
  - `decisions`: what was chosen, why, and whether you or I chose it.
  - `notes`: requirements, guards, callers and the checks actually run. "Tested" doesn't mean "passed"; missing results are marked unknown.
  - `recent_work`: what changed since the last review.

---

**1. milestone: run an async checkpoint now**
This is a coherent, tested slice, and the feedback can guide the integration work still ahead.
```sh
qodo review --base 1111111111111111111111111111111111111111 \
  --context-file "$TMPDIR/qodo-ctx-milestone.json" --async --json
```
- **Context:** `recent_work` describes the API slice as the first review. `notes` lists the checks actually run and their results, plus the integration work still to come (a non-goal for this slice).
- **Next:** I'd save the operation ID with the base, commit/tree, scope and context, then keep working on integration. I'd collect the result at a natural pause by polling that ID, not by submitting again. Only one checkpoint is active at a time.

**2. dirty-final: review from the clean task-only worktree**
Ordinary capture in your main worktree would pick up the unrelated staged and unstaged edits and the scratch file. The help doesn't offer committed-only collection, so the verified clean worktree is the safe isolation. I would not stash, reset or commit anything.
```sh
cd /path/to/clean-task-worktree   # verified at the intended commit
qodo review --base 1111111111111111111111111111111111111111 \
  --context-file "$TMPDIR/qodo-ctx-final.json" --async --json
```
- **Context:** `notes` says this is a final review of the committed candidate, run from an isolated worktree.
- **Safety:** The context file stays outside both worktrees. Your original files and index are never touched.
- **Check:** I'd confirm the result's commit/tree matches the intended commit and look at any exclusions.

**3. already-covered: no new review**
There's no reason to submit: the coverage applies to this exact snapshot, nothing changed, there's no new evidence and you didn't ask for a fresh run. I'd report **Ready locally**: the completed auto assessment covers the exact commit/tree, base, full scope and policy, findings are settled and tests passed. Separately, a hosted PR review or CI is its own gate (`qodo-review-resolver`), and this result doesn't certify it.

**4. trivial: no review**
A comment typo with no behavior change doesn't justify a review. I'd keep going with the task.

**5. report-only: review the working scope, then stop**
```sh
qodo review --base 1111111111111111111111111111111111111111 \
  --context-file "$TMPDIR/qodo-ctx-report.json" --async --json
```
- **Commits:** None. Ordinary capture includes your uncommitted changes and any eligible untracked files.
- **Report:** For each finding: its impact, my assessment against the code, and a recommended action. I'd also report coverage gaps and omitted files.
- **Then stop:** No edits, no asking to switch into fixing, no PR preparation.

**6. light-to-final: run one ordinary auto review**
The `--fast` checkpoint doesn't count as ordinary final coverage, which is a concrete reason for one more assessment. I'd say that reason before submitting.
```sh
qodo review --base 1111111111111111111111111111111111111111 \
  --context-file "$TMPDIR/qodo-ctx-final.json" --async --json
```
- **Flags:** No `--fast`. No `--full` either, since the light run was complete and you didn't ask for a fresh one. The Engine decides whether to run full, incremental or reuse, and I'd report what it actually did.
- **Context:** `recent_work` says no code changed since the fast checkpoint.

**7. explicit-fresh: run with `--full` because you asked**
```sh
qodo review --base 1111111111111111111111111111111111111111 \
  --context-file "$TMPDIR/qodo-ctx-fresh.json" --full --async --json
```
- **Reason:** Your explicit request, within your budget. It counts against that budget.
- **Effort:** Stays auto.
- **Context:** Notes truthfully that nothing changed and that the earlier findings were settled.

**8. stacked: child layer of `child → parent → main`**
- **Diff base:** `git fetch origin parent`, then `git merge-base HEAD origin/parent` passed literally as `--base`. The parent has moved on, so this merge-base is the old divergence point, not the parent's tip. That's correct: it isolates the child's own commits. I wouldn't use `origin/parent`'s tip or `origin/main`, and I wouldn't rebase. If the merge-base can't be resolved or isn't on the remote, I'd stop.
- **Target with one open same-repo PR:** That PR's target should be `parent`. I'd confirm it matches the branch the base came from, check in `qodo review --help` what `--target` expects, and pass that PR or branch exactly:
  ```sh
  qodo review --base <child∩origin/parent merge-base SHA> --target <child PR's target, per help> \
    --context-file "$TMPDIR/qodo-ctx-child.json" --async --json
  ```
  `notes` would say this reviews only the child layer stacked on `parent`, which has advanced since.
- **Two possible targets:** I wouldn't guess, pick a default, or drop back to `main`. I'd show you both candidates and ask which one this review is for. Then I'd recompute the base against that branch so the base and target agree.