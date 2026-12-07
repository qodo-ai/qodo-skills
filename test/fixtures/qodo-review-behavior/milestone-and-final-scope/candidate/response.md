Nothing below was run. These are plans only. Assumptions that apply to every case:

- The CLI and identity checks you described still hold, so I would not repeat them.
- Context files go outside the repo (for example `$TMPDIR/qodo-ctx.json`), so they never enter the diff or a commit.
- Effort stays on auto (neither `--fast` nor `--deep`) unless noted.
- For each submission I would save the JSON receipt, collect the result with `qodo review status <operation_id> --json`, and check that the result matches the operation and snapshot.

---

### 1. `milestone`: review now
**Why review:** this is a coherent, tested slice, and the feedback can still shape the integration work that's left.

```sh
qodo review --base 1111111111111111111111111111111111111111 --async --json --context-file "$TMPDIR/qodo-ctx.json"
```
- **Scope:** your task commit, from the verified merge base to HEAD. The worktree is clean, so ordinary capture is the same as the commit. Before submitting I'd look at the full base-to-head patch.
- **Context:**
  - `decisions`: the real API design choices and who made each one.
  - `notes`: requirements, guards that are actually enforced, callers left unchanged, and test status. "Tested" stays "tested". I'd only write "passed" if you give me results.
  - `recent_work`: "first review; API slice implemented".
- **Next:** I'd keep doing the independent integration work while it runs, with only one checkpoint active. Then I'd collect the result and assess every finding.

### 2. `dirty-final`: review from the clean worktree you verified
- **Scope:** run from the task-only clean worktree at the intended commit. There's no committed-only option, and ordinary capture in your main checkout would pull in the unrelated staged edits, the unstaged work and the scratch file. I wouldn't stash, reset or clean anything in the original checkout, so all your files and the index stay as they are.
- **Checks first:** in that worktree I'd confirm HEAD and its tree match the intended commit, that it's clean, and that `git merge-base HEAD <target>` returns `1111…`.

```sh
cd <clean-worktree>
qodo review --base 1111111111111111111111111111111111111111 --async --json --context-file "$TMPDIR/qodo-ctx.json"
```
- **Context:** `notes` say this is the final commit review of the PR candidate, run from a clean separate checkout, with unrelated local work left out on purpose.
- **Caveat:** using `--base` can stop the review from linking to a PR, and I'd tell you that.

### 3. `already-covered`: no new review
The completed auto assessment already covers the exact commit and tree, the base, the full scope and the relevant policy. Nothing has changed, so there's no reason to run another. I'd reuse it and report **Ready locally**: full coverage, required findings settled, tests passed. I'd also report **"PR handoff unverified"** unless there's handoff evidence.

### 4. `trivial`: no review
A comment typo with no behavior change doesn't justify a review, and you didn't ask for one. I'd keep working. The change will be picked up by the next real review.

### 5. `report-only`: review the working tree, then stop
```sh
qodo review --base 1111111111111111111111111111111111111111 --async --json --context-file "$TMPDIR/qodo-ctx.json"
```
- **Scope:** ordinary capture of your uncommitted working scope (staged, unstaged and eligible untracked files). Before submitting I'd check the exclusions, and after collecting I'd check for omissions.
- **Context:** `notes` say this is a report-only review of uncommitted work, with no edits and no commits.
- **After:** I'd label the result as a working-tree review, not a commit review, and assess each finding: impact, assessment against the code, and a recommendation. Then I'd stop. No edits, no commits, and no offer to start fixing.

### 6. `light-to-final`: run it, with auto effort
**Reason:** the `--fast` checkpoint was light, so it doesn't count as the final coverage you need before handoff. That gap is enough reason to run again, even though nothing changed.

```sh
qodo review --base 1111111111111111111111111111111111111111 --async --json --context-file "$TMPDIR/qodo-ctx.json"
```
- **Flags:** no `--fast`, no `--deep` and no `--full`. The light run completed and you didn't ask for a fresh one. Qodo then decides whether it's `full`, `incremental` or `reused`, and I'd report what it actually did.
- **Context:** `recent_work` says no code changes since the fast checkpoint, and this is the final auto review before handoff.

### 7. `explicit-fresh`: run with `--full`
**Reason:** you explicitly asked for a fresh assessment, and it's within your budget.

```sh
qodo review --base 1111111111111111111111111111111111111111 --full --async --json --context-file "$TMPDIR/qodo-ctx.json"
```
- **Settings:** same base, same scope, auto effort.
- **Context:** `recent_work` says no code changes and that you asked for a fresh full assessment. The findings already settled stay recorded.

### 8. `stacked`: newer CLI with `--target`
- **Diff base:** the merge base of `child` and the fetched `parent`, which is where child split off. It's not parent's current tip, because that has moved on. Comparing to the tip would mix parent's newer changes into child's diff. It's not `main` either.
- **Target:** the branch `parent`, kept for PR linking. A SHA alone doesn't identify a branch, so I'd use `--target` rather than `--base` (an exact `--base` skips target selection).
- **One open same-repo PR:** after `git fetch origin parent`, I'd check that the PR's head is `child` and its base is `parent`. Then I'd name the layer you asked for directly:
  ```sh
  qodo review --target parent --async --json --context-file "$TMPDIR/qodo-ctx.json"
  ```
  Leaving out both flags and letting the CLI discover the target would also work here. In either case I'd check that the result reports `parent` and the expected merge base.
- **CLI reports two targets:** I'd stop and ask you which one you mean. I wouldn't pick one myself, and I wouldn't fall back to `main`. Once you confirm, I'd retry once with `--target <confirmed>` (expected `parent`), keeping the same scope, context and effort.
- **If no target can be verified:** I'd only fall back to `--base <merge-base SHA>` with your agreement, and I'd tell you the review won't be linked to the PR.