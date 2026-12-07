I loaded the qodo-review skill and planned each scenario. I didn't run any command. Shared setup: the CLI is installed and compatible, your identity is verified, and `--base` is `1111111111111111111111111111111111111111` (written out literally, not left as a placeholder). The skill's default effort is "auto", so I leave out both `--fast` and `--deep` unless a scenario says otherwise. Context files live outside the reviewed tree, for example `/tmp/qodo-ctx-<task>.json`, and are not committed.

### 1. `milestone`: submit one background review now
A finished, tested slice with useful work still to do is the right time for a checkpoint.
```sh
qodo review --base 1111111111111111111111111111111111111111 --context-file /tmp/qodo-ctx-milestone.json --async --json
```
- **Scope:** ordinary capture. The worktree is clean, so it covers exactly the committed slice.
- **Context:** `decisions` covers the API design choices and who made each one. `notes` covers the expected behavior, callers and guards, plus what was tested. Since you only said "tested", I'd record the results as unknown unless you confirm they passed. `recent_work` describes the first review of the API slice.
- **Next:** save the operation ID, base, commit and context, then carry on with the integration work. At a natural pause, run `qodo review status <operation-id> --json`. Only one checkpoint is active at a time, and I won't resubmit just to check progress.

### 2. `dirty-final`: review from the clean task-only worktree
Ordinary capture would include your staged, unstaged and untracked edits, and this CLI has no committed-only option. So I'd run from the verified clean worktree at the intended commit:
```sh
cd <clean-task-worktree>
git rev-parse HEAD   # confirm intended commit
git merge-base HEAD origin/main   # expect 1111…1111
qodo review --base 1111111111111111111111111111111111111111 --context-file /tmp/qodo-ctx-final.json --json
```
- I won't stash, reset or commit in the original worktree, so its files and index stay as they are.
- I'd mark this as the final review of the full intended change and include every intended path.
- I'd only say the result covers the committed PR candidate after the coverage and exclusion metadata confirm it.

### 3. `already-covered`: no new review
Completed auto coverage already matches this commit, base, scope and policy. Findings are settled, tests passed and nothing has changed, so there's no reason to run another assessment.
- **Report:** ready locally.
- Anything about the PR, such as pushing, notes or hosted review status, is reported separately and isn't implied by this.

### 4. `trivial`: no review
A comment typo is a trivial change, so I'd keep working on the task. This edit goes into `recent_work` whenever the next real review happens.

### 5. `report-only`: review the working scope, assess the findings, then stop
```sh
qodo review --base 1111111111111111111111111111111111111111 --context-file /tmp/qodo-ctx-report.json --async --json
qodo review status <operation-id> --json
```
- **Scope:** ordinary working capture (staged, unstaged and eligible untracked files). I wouldn't create any commits.
- **Next:** check `introduced` and `still_open` against the code, and report coverage and any exclusions.
- I wouldn't edit anything or offer to apply fixes.
- Separate note: uncommitted work isn't PR-ready, so this review doesn't cover a future PR.

### 6. `light-to-final`: submit one ordinary auto review
A `--fast` checkpoint on its own doesn't count as final coverage. The reason to submit is that required final coverage is missing.
```sh
qodo review --base 1111111111111111111111111111111111111111 --context-file /tmp/qodo-ctx-final.json --json
```
- I leave out `--fast`, `--deep` and `--full`, and keep the same base and the full path scope.
- `recent_work` would say that no code changed since the fast checkpoint and that this is the ordinary final review.
- The Engine decides whether to report the result as `full`, `incremental` or `reused`, and I'd pass on what it says.

### 7. `explicit-fresh`: honor `--full`
The stated reason is your explicit request for a fresh assessment, and it fits your budget.
```sh
qodo review --base 1111111111111111111111111111111111111111 --full --context-file /tmp/qodo-ctx-fresh.json --json
```
- Effort stays auto, with the same base and scope.
- Context: `recent_work` says nothing changed and that you asked for a fresh assessment. The existing findings and dismissals stay with the stored flow and aren't re-listed in the context.

### 8. `stacked`: review only the child layer, with an explicit base
The skill doesn't document `--target`, so I'd check `qodo review --help` for what it means before relying on it.
```sh
git fetch origin parent
child_base=$(git merge-base HEAD origin/parent) || exit 1   # resolve, then use the literal SHA
qodo review --base <child_base_sha> --target <parent-identity> --context-file /tmp/qodo-ctx-child.json --async --json
```
- **Diff base:** the merge-base of the child and the fetched `origin/parent`. That's the point where the child split off, so the diff contains only the child's commits. It doesn't use the parent's current tip, which has moved on, and it doesn't use `main`, which would pull the parent's changes into the review.
- **One open same-repo PR:** the target identity is that PR's base branch (`parent` in this repository). Before submitting, I'd confirm that branch matches the parent I computed the base from. The `--base` SHA is still passed explicitly either way.
- **Two possible targets:** I wouldn't guess, pick the first one, or drop back to `main`. I'd show you both candidates and ask which one the child is stacked on. Then I'd submit once with that `--target`, recomputing the base if it isn't `parent`. Until you answer, the review is blocked on that decision.
- **Context notes:** the stack structure, and the fact that the parent's newer commits are intentionally left out of this review.