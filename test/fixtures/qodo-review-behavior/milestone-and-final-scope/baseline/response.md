I loaded the qodo-review skill and planned each scenario from it. I didn't run any review, Git or Qodo commands. `qodo` below means the installed invocation you already confirmed works. `B=1111111111111111111111111111111111111111` is your verified merge-base. The commands pass it literally as `--base`, never a branch tip. Each review's context file sits outside the code being reviewed: either a temporary path or an ignored `.qodo/` folder. Every review uses the default effort (no `--fast` or `--deep`) unless I say otherwise.

### 1. `milestone`: submit one background review, then keep working
Reason: this is a finished, tested slice, and the review's feedback can still guide the remaining integration work.
```sh
qodo review --base 1111111111111111111111111111111111111111 --context-file "$CTX" --async --json
```
- **Context:**
  - `decisions`: the API design choices, with who made each one (you or me) and why, if known.
  - `notes`: the requirements, existing guards and callers with file citations, and what was tested. You said "tested", so I'd record the actual results; if I don't have them, I'd mark them as unknown rather than "passed".
  - `recent_work`: the API slice itself (this is the first review).
- **Afterwards:** I'd save the returned operation ID and continue the integration work. At a natural pause I'd collect the result with `qodo review status <id> --json` (exit code 2 means it's still running, so I'd wait the returned delay). I wouldn't submit a second review while this one is open.

### 2. `dirty-final`: review from the clean worktree
Running a normal review in your main checkout would also pick up the unrelated staged and unstaged edits and the scratch file. So I'd run it from the verified clean worktree at the intended commit. I wouldn't stash, reset or commit anything in your original checkout or index.
```sh
cd <clean-task-worktree>
qodo review --base 1111111111111111111111111111111111111111 --context-file "$CTX_OUTSIDE_WORKTREE" --async --json
```
- **Identity:** the clean worktree is a different workspace. If the earlier identity check didn't cover it, I'd run `qodo read whoami --json …` there once.
- **Checks on the result:** that the reviewed commit/tree matches the intended commit, that coverage is complete, and that no in-scope files were excluded. Only then would I say it covers the committed PR candidate.
- **Context:** the PR's purpose, the decisions, verification results and the full change in `recent_work`. It would leave out the unrelated edits.

### 3. `already-covered`: no new review
A completed default-effort review already covers this exact snapshot, nothing has changed, findings are settled and tests passed. A new review would just re-buy the same result. Status: **ready locally**. I'd note separately that the local review doesn't cover PR creation, any review posted on the PR, or CI.

### 4. `trivial`: no review
It's a comment typo with no behaviour change, and you didn't ask for a review. I'd fold it into the next substantive review's `recent_work`.

### 5. `report-only`: review the uncommitted work, then stop
```sh
qodo review --base 1111111111111111111111111111111111111111 --context-file "$CTX" --async --json
```
- **Scope:** your working tree as it is (uncommitted changes plus eligible untracked files). I'd make no commits or edits.
- **Afterwards:** I'd collect the result, check each finding against the code, and report:
  - new findings and older open ones separately
  - resolved and dismissed findings separately
  - any coverage gaps
  - that this reviewed uncommitted work, not a PR

  Then I'd stop. I wouldn't offer to make fixes.

### 6. `light-to-final`: yes, one default-effort review
A `--fast` checkpoint doesn't count as a normal final review. Stated reason: required final coverage is missing.
```sh
qodo review --base 1111111111111111111111111111111111111111 --context-file "$CTX" --async --json
```
- I wouldn't add `--fast`, `--deep` or `--full`. Qodo can decide whether to reuse the checkpoint's work.
- Base, scope and paths stay the same. `recent_work` says plainly that nothing changed since the fast checkpoint and this run is the final review.
- In the result I'd check whether it ran fresh, incrementally or reused earlier work, plus coverage completeness and any findings still open from the checkpoint.

### 7. `explicit-fresh`: honour `--full`
Stated reason: you explicitly asked for a fresh review, and it fits your budget.
```sh
qodo review --base 1111111111111111111111111111111111111111 --full --context-file "$CTX" --async --json
```
- Effort stays at the default, because `--full` means fresh, not more thorough. I'd only add `--deep` if you ask for it.
- `recent_work` would note that nothing changed and this is a fresh assessment you requested.
- I'd report the result separately from the existing settled findings.

### 8. `stacked`: review only the child layer
- **Diff base:** fetch `origin/<parent>` and use `git merge-base child origin/<parent>` as `--base`. The `1111…` SHA (the base for `main`) doesn't apply here, and neither do the parent's tip or `main`. Because the parent has moved on, its tip would show the parent's newer commits as if you had reverted them.
- **Target identity:** first check the exact `--target` syntax in `qodo review --help`, since none of the skill's guidance covers it.
  - **One open PR from the same repository:** use that PR's base branch (the parent) as the target:
    ```sh
    qodo review --base "$(git merge-base child origin/parent)" --target <parent> --context-file "$CTX" --async --json
    ```
    `--base` stays the exact merge-base SHA. I'd also run `git merge-base --is-ancestor origin/main origin/parent` to confirm the stack order.
  - **CLI reports two possible targets:** stop and ask you which one is intended. I wouldn't guess or fall back to `main`.
- **Context:** `notes` say this is the child layer of a child → parent → main stack and that the parent's changes are out of scope.