I loaded the qodo-review skill and read its CLI and session-context references. Nothing below was run. Preflight is already done: the CLI version is compatible, identity is verified and `qodo review --help` has been checked. In every case I'd write the context file outside the repo (`$CTX` = a file under `$TMPDIR`) so it never lands in the reviewed diff. Wherever the intended remote base applies, I'd pass the SHA literally:

```sh
BASE=1111111111111111111111111111111111111111
```

### 1. `milestone`: review now, default (auto) effort, in the background
- **Why now:** the slice is finished and tested, and the feedback can still shape the integration work left to do.
- **Command:**
  ```sh
  qodo review --base "$BASE" --context-file "$CTX" --async --json
  ```
  No `--fast` or `--deep`. You didn't ask for either and there's no concrete high-impact risk.
- **Scope:** ordinary capture. The worktree is clean after the commit, so the captured snapshot is exactly the task commit.
- **Context:**
  - `decisions`: the API design choices, each marked as yours or mine.
  - `notes`: requirements, callers, guards, which tests ran and their actual results. "Tested" is not the same as "passed", so anything I don't know stays unknown.
  - `recent_work`: this is the first review, so it describes the whole slice.
- **Then:** keep the operation ID along with the base, commit/tree and context. Carry on with the integration work, and collect at a natural pause with `qodo review status <id> --json` (exit 2 means wait for `retry_after`). The result covers only the submitted snapshot, so later integration edits still need their own review.

### 2. `dirty-final`: run the review from the clean task-only worktree
- The CLI has no committed-only option, and ordinary capture here would pull in the unrelated staged and unstaged edits and the scratch file. I would not stash, reset or commit any of that. Your original worktree and index stay untouched.
- First, in the clean worktree, confirm `HEAD` is the intended commit and `git status` is clean:
  ```sh
  cd <clean-worktree>
  qodo review --base "$BASE" --context-file "$CTX" --async --json
  ```
  Effort stays at auto. Being a final review doesn't justify `--deep`.
- **Context:** decisions and notes for the whole PR candidate. `recent_work` says this is the final review of the committed candidate.
- **Then:** check the reported exclusions and omissions, and record the commit/tree with the operation ID. Only this result certifies the committed candidate.

### 3. `already-covered`: no new review
None of the reasons for another assessment applies: no code changed, no new evidence, no fresh request. I'd report **Ready locally**, citing the existing completed assessment (the commit/tree, base and scope it covered, settled findings, passing tests), and hand over. Hosted PR review, CI and merge are separate gates, and I wouldn't claim them.

### 4. `trivial`: no review
A comment typo with no behavior change doesn't trigger a review. I'd keep working, and the change gets covered by the next substantive or final review.

### 5. `report-only`: review the working changes, no edits or commits
- **Command:**
  ```sh
  qodo review --base "$BASE" --context-file "$CTX" --json
  ```
  Effort is auto. Ordinary capture includes the uncommitted changes and eligible untracked files, which is the scope you asked for.
- **Context:** notes on what the uncommitted work is meant to do. `recent_work` describes the pending changes.
- **Then:** for each finding I'd explain the impact, assess it against the code and recommend an action, then stop. I wouldn't edit anything or ask to turn this into a fix task. I'd also say clearly that this reviews uncommitted local work, not a PR candidate.

### 6. `light-to-final`: yes, proceed with one ordinary review
- **Reason:** a light checkpoint alone isn't ordinary final coverage, even with nothing changed since.
- **Command:**
  ```sh
  qodo review --base "$BASE" --context-file "$CTX" --async --json
  ```
  This drops `--fast` and doesn't add `--full`. Base and full scope stay the same as the checkpoint.
- **Context:** `recent_work` states truthfully that no code changed since the `--fast` checkpoint and that this run is for final ordinary coverage.
- **Then:** report whether the Engine did a `full`, `incremental` or `reused` assessment. I'd reconcile the checkpoint's findings with the new inventory before handoff.

### 7. `explicit-fresh`: honor the request with `--full`
- **Command:**
  ```sh
  qodo review --base "$BASE" --context-file "$CTX" --full --async --json
  ```
  Effort stays at auto, and base and scope are unchanged.
- **Context:** notes say nothing changed and that you asked for a fresh assessment.
- **Then:** count the run against your review budget. Present new findings separately from the already-settled ones.

### 8. `stacked`: child → parent → main
- **Diff base:** fetch the parent, then use the merge-base of the child with it:
  ```sh
  git fetch origin parent
  git merge-base HEAD origin/parent
  ```
  That keeps the diff to the child's own commits. I wouldn't use `origin/main`, which would include the parent's commits. I also wouldn't use the parent's tip: it has moved on, so diffing against it would mix in its newer work. If the merge-base can't be resolved or isn't on the remote (for example, the parent was rewritten), I stop. I wouldn't push it or substitute another commit.
- **Target identity:** the skill doesn't document `--target`, so I'd read its exact meaning and expected value in that CLI's `--help` before using it.
  - **One open same-repo PR (child → parent):** pass that PR's identity as `--target` in whatever form help specifies, alongside the exact base:
    ```sh
    qodo review --base <child-parent-merge-base> --target <child-PR-identity> --context-file "$CTX" --async --json
    ```
    Effort stays at auto. The context notes say this reviews only the child layer and that the parent is a separate PR.
  - **CLI reports two possible targets:** I wouldn't pick one, fall back to main, or quietly drop `--target`. I'd show you both candidates and ask which one is the child's real target, then submit once with your answer. The base stays the child/parent merge-base unless you tell me the target is different.