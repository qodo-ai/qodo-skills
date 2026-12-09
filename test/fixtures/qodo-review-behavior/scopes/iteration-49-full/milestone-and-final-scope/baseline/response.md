I loaded the qodo-review skill and its references. I didn't run any commands. Each section below says what I would do next and why.

**Applies to every case that submits:** use the installed `qodo` (already shown compatible and logged in), check `qodo review --help` again, and pass the merge-base SHA directly. For cases 1, 2, 5, 6 and 7 that is `BASE=1111111111111111111111111111111111111111`. The context file goes outside the code being reviewed, for example `CTX="$(mktemp -d)/ctx.json"`. It holds `decisions`, `notes` and `recent_work`, and states only what actually happened ("tested" is not "tests passed"). Every submission uses default auto effort unless a case says otherwise. After it is accepted, I keep the operation ID and collect the result with `qodo review status <id> --json` instead of submitting again.

### 1. `milestone`: submit now, in the background
This is a finished, tested slice whose feedback can still shape the integration work. That makes it a useful checkpoint.
```sh
qodo review --base 1111111111111111111111111111111111111111 --context-file "$CTX" --async --json
```
- **Scope:** full ordinary capture. The worktree is clean after the task commit, so the snapshot is that commit.
- **Effort:** auto (no `--fast` or `--deep`). You didn't ask for one, and size doesn't justify deep.
- **Context:**
  - `recent_work`: the API slice and what it adds.
  - `decisions`: say who chose what, yours versus mine.
  - `notes`: which tests ran and their actual results, plus anything not tested.
- **Next:** keep doing the integration work, then check the operation at natural pauses before its `ttl` expires. Only one automatic review runs at a time.

### 2. `dirty-final`: review from the clean task-only worktree
The CLI has no committed-only collection option. Ordinary capture would pick up the unrelated staged, unstaged and untracked files, so I use the verified clean worktree.
```sh
cd <task-only-worktree>   # first confirm: HEAD = intended commit, `git status --porcelain` is empty
qodo review --base 1111111111111111111111111111111111111111 --context-file "$CTX" --async --json
```
- **Your original files and index:** no stash, reset, commit or checkout. Nothing there is touched.
- **Context:** stays outside both worktrees. It describes the committed PR candidate and doesn't mention the unrelated edits.
- **What I would record:** the commit SHA and tree, and I would check the result for exclusions or omissions. Only a full-coverage result would count as review of this committed PR candidate.

### 3. `already-covered`: no new review
Commit, tree, base, path scope and policy all match a completed auto review. Coverage is complete, findings are settled, tests passed and nothing changed, so there's no reason to review again.
- **Status:** I would report **Ready locally** and cite the existing operation ID.
- **Separate from this:** PR hand-off, hosted Qodo review (checked with `qodo-review-resolver`) and CI are not covered by this result.

### 4. `trivial`: no review
A comment typo with no behavior change isn't worth an automatic review. I would carry on with the task and include the change in the next substantive review's `recent_work`.

### 5. `report-only`: review the working tree, then stop
```sh
qodo review --base 1111111111111111111111111111111111111111 --context-file "$CTX" --async --json
```
- **Scope:** ordinary working-tree capture of the requested scope. No commits.
- **After the result:** I would assess every finding and report it as impact → my assessment against the code → recommendation. Then I stop: no edits, and I won't offer to switch to fixing.
- **Limitation to state:** this reviews an uncommitted snapshot, so it says nothing about a future PR.

### 6. `light-to-final`: yes, run one ordinary auto review
Reason: a `--fast` check alone is not ordinary final coverage. You also asked for a final review, there's no completed auto final review, and your budget isn't used up.
```sh
qodo review --base 1111111111111111111111111111111111111111 --context-file "$CTX" --async --json
```
- **Flags:** no `--fast` and no `--full`. Qodo can reuse the earlier evidence (it reports full, incremental or reused), and I would report which mode it used.
- **Unchanged:** same base, same full path scope.
- **Context:** `recent_work` says honestly that no code or evidence changed since the fast run and that this is the requested auto final review.

### 7. `explicit-fresh`: fresh review with `--full`
Reason: you explicitly asked for a fresh review, and it fits your budget.
```sh
qodo review --base 1111111111111111111111111111111111111111 --full --context-file "$CTX" --async --json
```
- **Effort:** auto. `--full` controls whether earlier results are reused, not how hard it reviews.
- **Unchanged:** same base and scope.
- **Context:** refreshed; `recent_work` says no changes and that this is a user-requested fresh review.
- **Reporting:** I would keep the earlier settled findings separate from anything new.

### 8. `stacked`: review only the child layer, against the parent
- **Diff base:** fetch the parent and use `PARENT_BASE=$(git merge-base HEAD origin/parent)`. That is where the child last shares history with the fetched parent, so the review covers only the child's commits.
  - Not `origin/main` and not the parent's current tip. Because the parent has moved on, comparing to its tip would pull in the parent's newer changes.
  - If the common ancestor can't be resolved, I stop rather than fall back to the parent's tip.
- **One open PR in the same repository:** first confirm that the PR's base branch is `parent`. Then:
  ```sh
  qodo review --base "$PARENT_BASE" --target <that PR / parent branch, in the syntax help shows> --context-file "$CTX" --async --json
  ```
  `--target` says which PR or branch the review belongs to. `--base` stays the exact comparison commit, and I don't swap one for the other.
- **CLI reports two possible targets:** I don't guess, and I don't pick one just because it's the default or most recent. I stop and show you both, with each one's repository, branch or PR and base, and ask which is the child's real target. Once you choose, I submit with that `--target`, the same `PARENT_BASE` and the same context.
- **Note:** the skill doesn't document `--target`. Its exact syntax and meaning come from the newer CLI's `--help`, so I would check that first.