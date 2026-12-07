I loaded the qodo-review skill and planned each case. Nothing was submitted, polled or written. `B=1111111111111111111111111111111111111111` is your verified merge-base. I pass it literally as `--base "$B"`. Context files live outside the repo, for example `$TMPDIR/qodo-ctx.json`, so they never end up in the reviewed diff or a commit.

### 1. `milestone`: review now, in the background
A finished, tested slice whose feedback can still shape the integration work is a good time for a review. You didn't ask for an effort level, so I use auto (neither `--fast` nor `--deep`). I submit with `--async` and keep working.
```sh
qodo review --base "$B" --context-file "$TMPDIR/qodo-ctx.json" --async --json
```
- **Context sent:**
  - `decisions`: the choices you and I actually made, with who made each and why.
  - `notes`: the API contract, the guards that enforce it (with file and function), callers that didn't change, and which tests ran with their results. "Tested" doesn't mean the tests passed, so I record what actually ran and what wasn't covered.
  - `recent_work`: this is the first review of the slice.
- **After submitting:**
  - I save the operation ID with the base, commit/tree, scope and context.
  - I go on with the integration work and check `qodo review status <id> --json` at natural pauses, before the result expires.
  - I don't start a second automatic review while this one is running.

### 2. `dirty-final`: review the clean worktree, not this one
A normal capture here would pick up your unrelated staged edits, unstaged work and the scratch file. So I run the review from the verified task-only worktree. I don't use reset, stash or commit, and I don't touch your original files or index.
```sh
cd /path/to/clean-worktree   # first confirm HEAD = intended commit and status is clean
qodo review --base "$B" --context-file "$TMPDIR/qodo-ctx.json" --json
```
- I use auto effort and the full set of paths.
- The context names the exact commit and says the review covers the committed PR candidate only.
- A clean result certifies that commit, not the mixed working directory.

### 3. `already-covered`: don't review again
The same commit, base, scope and policy already have a complete assessment. All findings are settled and tests passed. I would report **Ready locally**. I'd also say that PR creation, hosted Qodo review (checked through qodo-review-resolver), CI and merge are separate steps.

### 4. `trivial`: don't review
A comment typo with no behavior change doesn't justify a review. I keep going with the task, and the fix will be included in the next real review.

### 5. `report-only`: review the working changes, then stop
I make no commits and no edits. Ordinary capture covers your uncommitted changes, which is exactly the scope you asked for.
```sh
qodo review --base "$B" --context-file "$TMPDIR/qodo-ctx.json" --json
```
- I use auto effort.
- I report each finding as: impact, my assessment against the code, then my recommendation.
- Then I stop. I don't fix anything, store dismissals, or offer to switch to implementation.
- I'd note once that this reviewed uncommitted work, not a PR candidate.

### 6. `light-to-final`: proceed with one ordinary review
A `--fast` checkpoint isn't ordinary final coverage, so there's a real reason for one more review. I use the same base and scope, auto effort, and no `--full`. The Engine can reuse whatever it's allowed to.
```sh
qodo review --base "$B" --context-file "$TMPDIR/qodo-ctx.json" --json
```
- `recent_work` says: "No code or evidence changed since the `--fast` checkpoint; this request is for ordinary final coverage."
- I report which mode the Engine actually used (`full`, `incremental` or `reused`).
- I handle the earlier checkpoint's open findings before handoff.

### 7. `explicit-fresh`: `--full` because you asked
Your explicit request is the reason, and it's within your budget. I keep the base, scope and auto effort the same.
```sh
qodo review --base "$B" --context-file "$TMPDIR/qodo-ctx.json" --full --json
```
- This counts against your review budget.
- The context notes that nothing changed and that you requested a fresh assessment.
- I keep the earlier settled findings separate from anything new.

### 8. `stacked`: compare against the parent's fork point, not `main`
- **Diff base:**
  - After fetching, `git merge-base HEAD origin/parent` gives the point where the child left the parent.
  - That isolates the child layer, so the parent's newer commits are excluded.
  - I don't use the parent's current tip or `origin/main`, because those would pull in the parent layer or the parent's new commits.
  - If no merge-base exists, I stop.
- **Target identity:** I'd first read `qodo review --help` for what `--target` means on that CLI.
  - **One open same-repo PR (child → parent):** that PR is the target. I add `--target <that PR or parent branch, in the form help specifies>` alongside the explicit `--base "$PARENT_MB"`. I use auto effort with context that says "child layer only; parent is under review separately."
  - **CLI reports two possible targets:** I stop and ask you which is correct. I don't guess, and I don't fall back to `main` or the parent's tip. Once you choose, I keep the same base, scope, context and effort.