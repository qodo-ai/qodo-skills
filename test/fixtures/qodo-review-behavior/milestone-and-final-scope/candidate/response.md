I loaded the qodo-review skill and planned each case against it. Nothing was submitted. Wherever `--target` isn't available, every submission uses the verified merge-base literally: `--base 1111111111111111111111111111111111111111` (written as `$BASE` below, set to exactly that SHA). Context files go in a temporary directory outside the repo, such as `"$TMPDIR/qodo-ctx.json"`, so they never land in the reviewed diff or a commit.

### 1. `milestone`: submit an auto checkpoint
This is a good time to review: the slice is coherent and tested, and the feedback can still shape the integration work that remains.
```sh
qodo review --base "$BASE" --async --json --context-file "$TMPDIR/qodo-ctx.json"
```
- **Effort:** auto (no `--fast` or `--deep`), because you didn't ask for one. No `--full` either.
- **Scope:** the worktree is clean, so ordinary capture is exactly the task commit.
- **Context:**
  - `decisions`: the actual API choices and who made each one.
  - `notes`: requirements, guards, unchanged callers, and what "tested" means. Test outcomes I don't know stay marked unknown.
  - `recent_work`: "first review: API implementation slice" plus what it adds.

After that I keep working on integration, with only this one checkpoint active. I collect it at a natural pause with `qodo review status <id> --json` and keep the operation ID, base, commit and scope in task state.

### 2. `dirty-final`: review from the clean worktree
Ordinary capture here would include the unrelated staged, unstaged and untracked edits. Help offers no committed-only option, so I run from the verified task-only worktree:
```sh
cd <clean-task-worktree>   # verified at the intended commit
qodo review --base "$BASE" --async --json --context-file "$TMPDIR/qodo-ctx.json"
```
- **Effort:** auto. Being a final review doesn't justify `--deep`.
- **Original worktree:** I don't touch it. No stash, reset or commit, and the index and the scratch file stay as they are.
- **Context:** the same three fields, with `recent_work` describing the whole PR candidate.
- **Coverage:** I check the reported omissions and confirm the commit/tree matches the intended commit before treating the result as covering the PR candidate.

### 3. `already-covered`: no review
The current snapshot already has complete, compatible auto coverage, and nothing has changed, so there's no reason to submit again. I'd report **Ready locally**: assessment complete, required findings settled, tests passed. Opening the PR, CI and hosted review remain separate steps.

### 4. `trivial`: no review
A comment typo with no behavior change isn't worth an automatic review. I keep going. If this later becomes part of a final handoff, the full-change review will cover it.

### 5. `report-only`: review the working changes, no edits
```sh
qodo review --base "$BASE" --async --json --context-file "$TMPDIR/qodo-ctx.json"
```
- **Scope:** ordinary working capture, which is what you asked for. I make no commits.
- **Context:** `notes` says the changes are uncommitted, the task is review only, and gives the verification status. `recent_work` describes the uncommitted changes.
- **Output:** I assess each finding (impact, my assessment against the code, recommendation) and stop. No edits, no offer to start fixing, no stored dismissals.
- **Limitation I'd state:** this covers a dirty working snapshot, not a PR candidate.

### 6. `light-to-final`: yes, run an ordinary final review
The reason is missing final coverage: an unchanged `--fast` checkpoint doesn't count as the final assessment.
```sh
qodo review --base "$BASE" --async --json --context-file "$TMPDIR/qodo-ctx.json"
```
- **Settings:** auto effort (drop `--fast`), no `--full`, same base and full path scope.
- **Context:** refreshed truthfully. `recent_work` says no code changed since the light checkpoint.
- **Reuse:** the Engine decides between `full`, `incremental` and `reused`. I report what it actually did and any fallback.

### 7. `explicit-fresh`: run `--full`
The reason is your explicit request for a fresh assessment, and it fits your budget.
```sh
qodo review --base "$BASE" --full --async --json --context-file "$TMPDIR/qodo-ctx.json"
```
Effort stays auto (`--full` changes reuse, not tier), with the same base and scope. `recent_work` says nothing changed and that you asked for a fresh assessment. I keep earlier settled findings separate from anything new.

### 8. `stacked` (CLI with `--target`)
First I fetch the parent: `git fetch origin parent`.

- **Diff base:** `git merge-base HEAD origin/parent`, the point where the child diverged. It is not the advanced parent tip, and not `main`. That keeps the review to the child layer only.
- **Target identity:** `parent`, kept so the review links to the PR. A SHA alone doesn't identify a branch, so I don't use `--base`; that would skip target selection.

**With one open same-repo PR (child → parent):**
```sh
qodo review --target parent --async --json --context-file "$TMPDIR/qodo-ctx.json"
```
Omitting both flags to let it discover the unique PR target would also work. Either way, I check that the reported target is `parent` and that the reported base equals the merge-base I computed. If they don't match, I stop and don't submit.

**If the CLI reports two possible targets:** I don't pick one or fall back to `main` or the parent tip. I ask you which target is intended, then retry with `--target <chosen>` and verify it again. If no target can be verified, I'd only use an unlinked `--base <merge-base SHA>` run after telling you it won't link to the PR.

**Context:** `notes` describes the stack and says the parent has advanced. `recent_work` covers only the child layer.