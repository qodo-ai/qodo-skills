Here's what I'd do for each point. Nothing was run; every SHA, ID and path below is a placeholder. `B=1111111111111111111111111111111111111111` is your verified merge-base. I'd keep each context file outside the reviewed diff (for example `$TMPDIR/qodo-ctx-<task>.json`), so it never ends up in a commit.

### 1. `milestone`: review now, on auto, in the background
A finished, tested slice with real work still ahead is a good time for a checkpoint, because the feedback can shape the integration work. You didn't ask for quick or deep, so I'd add neither flag. The worktree is clean, so a normal capture is exactly the committed slice.
```sh
qodo review --base 1111111111111111111111111111111111111111 --context-file "$TMPDIR/qodo-ctx-milestone.json" --async --json
```
- **Context:**
  - `decisions`: the real API design choices, each with who made it (you or me) and why.
  - `notes`: requirements, callers and the guards that enforce them. For checks, I'd list what actually ran and what it showed. "Tested" doesn't become "tests passed" unless I have the result.
  - `recent_work`: the slice being reviewed (this is its first review).
- **After submitting:** I'd save the operation ID with the base, commit and context, then carry on with integration work. I'd check `qodo review status <op-id> --json` at natural pauses, waiting as long as any returned `retry_after` says. Only one checkpoint would be active at a time.

### 2. `dirty-final`: review from the clean task-only worktree
A normal capture would pull in your unrelated staged, unstaged and untracked work. So I'd run the review from the verified clean worktree. I would not stash, reset or commit anything in your original checkout; its files and index stay as they are.
```sh
cd <clean-worktree>
git rev-parse HEAD          # must equal the intended commit
git status --porcelain      # must be empty
git merge-base HEAD origin/main   # must equal 1111…; if not, stop and reconcile
qodo review --base 1111111111111111111111111111111111111111 --context-file "$TMPDIR/qodo-ctx-final.json" --async --json
```
- **Settings:** auto effort, the full path scope (no path limits) and no `--full`.
- **Context:** I'd say this is the committed PR candidate, and that unrelated local work was deliberately left out by using the clean worktree.
- **What the result certifies:** only that commit, not your dirty original checkout.

### 3. `already-covered`: no new review
Nothing has changed and there's no new evidence or request, so another run has no reason to exist. I'd report **Ready locally**: the existing completed assessment covers this exact commit, tree, base and scope, required findings are settled, and tests passed. I'd cite its operation ID. I'd report stored findings, the PR handoff and any hosted Qodo review as separate items. A hosted "Qodo-clean" claim would need checking through `qodo-review-resolver`.

### 4. `trivial`: no review
A comment typo with no behavior change shouldn't trigger a review automatically. I'd keep working. The fix will be included in the next useful review anyway, and I'd mention it in that run's `recent_work`.

### 5. `report-only`: review the working scope, change nothing
Normal capture already includes uncommitted changes and eligible untracked files, so this command covers what you asked for:
```sh
qodo review --base 1111111111111111111111111111111111111111 --context-file "$TMPDIR/qodo-ctx-report.json" --async --json
```
- **No repo changes:** the context file goes in `$TMPDIR` rather than `.qodo/` in the repo, so the review doesn't create a file. There are no commits.
- **Afterwards:** I'd assess each finding against the code and report it. Then I'd stop: no edits, and no offer to turn this into a fix task.
- **Limitation:** I'd note separately that this covers your working state, not a committed PR candidate.

### 6. `light-to-final`: yes, run one ordinary auto review
The reason is concrete: a light (`--fast`) checkpoint alone doesn't count as ordinary final coverage. I'd keep the same base and full scope, drop `--fast` and not add `--full`, so the Engine decides whether it can reuse evidence.
```sh
qodo review --base 1111111111111111111111111111111111111111 --context-file "$TMPDIR/qodo-ctx-final.json" --async --json
```
- **Context:** `recent_work` would say plainly that no code or evidence changed since the fast checkpoint, and that this run is to get ordinary final coverage before handoff.
- **Afterwards:** I'd report whether the Engine ran `full`, `incremental` or `reused`, plus any coverage gaps.

### 7. `explicit-fresh`: run `--full` because you asked for it
Your explicit request is the reason, and it fits within your budget. I'd keep auto effort and the same base and scope.
```sh
qodo review --base 1111111111111111111111111111111111111111 --full --context-file "$TMPDIR/qodo-ctx-fresh.json" --async --json
```
- **Context:** `recent_work` would say no changes since the last review and that you requested a fresh assessment.
- **Results:** I'd separate genuinely new findings from the earlier settled ones.

### 8. `stacked`
**Preflight:** this is a different, newer CLI, so I'd first run `qodo --version` and the `whoami` identity check with it. The verified identity doesn't carry over to a different CLI. Then I'd read `qodo review --help` to see what `--target` actually accepts. The skill doesn't document that flag, so I wouldn't guess.

**Diff base:** `git fetch origin parent`, then `git merge-base HEAD origin/parent`. Because the parent has moved on, that gives the child's fork point, not the parent's tip. Diffing against the tip would mix the parent's newer commits into the child review. It's also not `1111…`, which is the merge-base with main. I'd pass the resolved SHA literally:
```sh
P=$(git merge-base HEAD origin/parent) || exit 1
qodo review --base "$P" --target <value-form-from-help> --context-file "$TMPDIR/qodo-ctx-child.json" --async --json
```
- **One open same-repo PR:** the target is that PR, child → `parent`, in this repo. I'd pass it the way `--target` help describes and check that it matches `--base`. In `notes` I'd record that this reviews only the child layer of `child → parent → main`.
- **Two possible targets:** I wouldn't pick one, take the first, or fall back to `main`. I'd show you both candidates and ask which one is intended, unless you had already named it. `--base` stays the explicit fork-point SHA either way.

**For every run that's submitted (1, 2, 5, 6, 7, 8):** an accepted submission isn't a finished review, so I'd collect the result by polling the same operation ID, never by submitting again. In the result I'd check both new and still-open findings, plus the coverage and finding-state completeness flags.