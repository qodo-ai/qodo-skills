Nothing below was run. These are the plans only. They assume the installed CLI already passed the version check, identity is verified and `--help` lists the flags you gave. `qodo` means that installed command. Each context file is written outside the repository so it never becomes part of the reviewed changes. "Auto" effort means passing neither `--fast` nor `--deep`.

---

### 1. `milestone`: submit an auto checkpoint now
**Why now:** this is a finished, tested slice, and the review can still shape the integration work that's left.

```sh
qodo review --base 1111111111111111111111111111111111111111 \
  --async --json --context-file /tmp/qodo-ctx/milestone.json
qodo review status <operation_id>    # poll the returned non-empty .operation_id; exit 2 = still running
```
- **Scope:** the clean worktree after the task commit. The base is the verified merge-base SHA, used as is.
- **Effort:** auto. You didn't ask for quick or deep, and there's no specific high-risk area to justify deep.
- **Context:**
  - `decisions`: the API choices actually made, and whether you or the agent made each one.
  - `notes`: the contract, guards and callers, plus test results exactly as they happened. "Tested" is not recorded as "passed" unless the results show it. Integration work is listed as out of scope for this slice.
  - `recent_work`: a description of the API slice, since this is its first review.
- **After:** check that the operation ID, commit and base in the result match what was sent. Read both `introduced` and `still_open` findings and the coverage flags. Only one automatic checkpoint runs at a time.

### 2. `dirty-final`: run a commit review from the clean task-only worktree
A normal capture would pick up the unrelated staged edits, the unstaged edits and the scratch file. The CLI has no committed-only option. So the review runs from the verified clean worktree:

```sh
cd <clean-task-worktree>
git rev-parse HEAD && git status --porcelain   # confirm the intended commit and an empty status
git merge-base HEAD <target-ref>               # confirm it equals 1111…
qodo review --base 1111111111111111111111111111111111111111 \
  --async --json --context-file /tmp/qodo-ctx/dirty-final.json
```
- I won't stash, reset or `git add` anything in your original checkout, so your files and index stay exactly as they are.
- **Effort:** auto. Being a final review doesn't by itself justify deep.
- **Context:** the full PR candidate in `recent_work`, plus decisions and verified test results. The unrelated edits are not mentioned as part of the change.
- **Ready for handoff only if:** the completed coverage matches the commit and its tree, the base, and the full scope.

### 3. `already-covered`: don't submit
A completed auto assessment already covers the exact commit, tree, base, scope and policy. Nothing has changed, so there's no reason for another review. I'd reuse it and report **Ready locally**: coverage complete, required findings settled, tests passed. Unless there's handoff evidence, I'd add "PR handoff unverified". Checking hosted review on the PR (with `qodo-review-resolver`) is a separate step.

### 4. `trivial`: don't review
A comment typo with no behavior change doesn't warrant a review. I'd keep working and mention the edit in `recent_work` at the next substantial review.

### 5. `report-only`: review the working tree and make no changes
```sh
qodo review --base 1111111111111111111111111111111111111111 \
  --async --json --context-file /tmp/qodo-ctx/report-only.json
```
- **Scope:** the requested staged, unstaged and eligible untracked files. Before submitting I'd check what's excluded, and I'd label the result a working-tree review, not a review of a commit.
- **Effort:** auto.
- **After:** for each finding I'd explain the impact, assess it against the code, and recommend an action, then stop. I won't edit, commit, offer to implement fixes or store any dismissals.

### 6. `light-to-final`: run one auto review
There's a specific reason to review again: final review needs ordinary coverage, and a `--fast` checkpoint alone isn't enough, even though nothing changed.

```sh
qodo review --base 1111111111111111111111111111111111111111 \
  --async --json --context-file /tmp/qodo-ctx/final.json
```
- No `--fast`, `--deep` or `--full`. The light checkpoint did complete, so a fresh assessment isn't required. Whether to run a full or incremental review, or reuse evidence, is the review engine's call, and I'd report whatever it reports.
- **Context:** `recent_work` says no code changed since the fast checkpoint and this is the ordinary final review. The rest of the context is refreshed truthfully.
- **Ready for handoff only if:** the result covers the commit, tree, base and full scope.

### 7. `explicit-fresh`: run with `--full`
The reason to review again is your explicit request, and it's within your budget.

```sh
qodo review --base 1111111111111111111111111111111111111111 --full \
  --async --json --context-file /tmp/qodo-ctx/fresh.json
```
- Effort stays auto. The base, scope and context stay the same.
- This run counts against your review budget. Polling for the result doesn't.

### 8. `stacked`: review the child layer against `parent`
- **Diff base:** `git merge-base HEAD origin/parent`, which is the child's original fork point. It is not parent's current tip, which has moved on, and not `main`'s 1111… SHA.
- **Target:** the `parent` branch, kept for PR linking. A SHA alone doesn't identify a branch.

```sh
git fetch origin parent
git merge-base HEAD origin/parent              # record as the expected diff base
qodo review --target parent --async --json --context-file /tmp/qodo-ctx/child.json
```
- **One open same-repo PR (child → parent):** I'd pass `--target parent` explicitly because you asked for a specific layer. Discovery with no flags would also find it. I wouldn't add `--base`, because an exact base skips target selection. After the run I'd confirm the CLI reports target `parent` and a base equal to the recorded merge-base.
- **Two possible targets reported:** I'd stop and ask which branch the child layer should be compared against, without guessing. Then I'd rerun once with `--target <chosen>`, keeping the same context and effort.
- **If the PR link can't be verified:** the fallback is `--base <that merge-base SHA>`, and I'd tell you the review won't be linked to the PR.
