I loaded the qodo-review skill and planned each scenario without running anything. Wherever `qodo` appears below, it means the installed command you already verified, and `BASE=1111111111111111111111111111111111111111` is your verified merge-base. Every context file is a complete UTF-8 JSON file with no BOM, kept outside the files being reviewed (e.g. `"$TMPDIR/qodo-ctx/<case>.json"`), so it can't show up in the diff or a commit.

### 1. `milestone`: review now, without waiting
This is a good time for a checkpoint. The slice is finished and tested, it hasn't been reviewed, and the feedback can still shape the integration work that's left. Your worktree is clean, so normal collection captures only the task commit. I'd use the default auto effort (no `--fast`/`--deep`), review all paths, and submit in the background:
```sh
qodo review --base 1111111111111111111111111111111111111111 --context-file "$TMPDIR/qodo-ctx/milestone.json" --async --json
```
- **Context:** `decisions` lists the API design choices, each marked as yours or mine, with the reason if known. `notes` covers the requirements, callers, existing guards, and which tests ran with their actual results ("tested" does not mean "passed"; anything unknown stays unknown). `recent_work` is the first-review description of the API slice.
- **After submitting:** I'd save the operation ID with the base, commit and scope. Then I'd go back to integration work and check `qodo review status <id> --json` at natural pauses. I wouldn't start a second review while this one is running.

### 2. `dirty-final`: review from the clean worktree
A normal capture would pick up your unrelated staged edits, unstaged work and scratch file, so the result wouldn't describe the PR candidate. I'd run the review from the verified clean worktree. I wouldn't touch your original working files or index: no stash, reset or commit.
```sh
cd /path/to/clean-worktree   # first confirm HEAD = intended commit and `git status --porcelain` is empty
qodo review --base 1111111111111111111111111111111111111111 --context-file "$TMPDIR/qodo-ctx/final.json" --async --json
```
- **Effort and scope:** auto effort, every intended path, and a check of any exclusions the CLI reports.
- **Base:** I'd confirm `git merge-base HEAD origin/main` in that worktree still returns the same SHA.
- **Context:** the final-candidate narrative, plus a note that the review ran in an isolated worktree at commit `<sha>`.

### 3. `already-covered`: no new review
A completed auto review already covers this exact commit, base, path scope and policy. All required findings are settled and tests passed. There's no reason for another review, so I'd report the work **ready locally** and hand it over. Separately, I'd say that the local review doesn't show the work is clean on the hosted PR. That would need a check with `qodo-review-resolver`, and CI and merge are their own steps.

### 4. `trivial`: no review
A typo fix in a comment doesn't need a review, and you didn't ask for one. I'd keep working and let it be covered by the next useful review.

### 5. `report-only`: review without editing
I'd review the working changes as they are, with no commit, auto effort and the requested scope:
```sh
qodo review --base 1111111111111111111111111111111111111111 --context-file "$TMPDIR/qodo-ctx/report.json" --async --json
```
- **Placement:** the context file goes in a temp directory. That keeps it out of the review without editing ignore files.
- **Report:** for each finding, the practical impact, my assessment against the code, and a recommendation. I'd also show any coverage gaps or omissions.
- **Then I stop.** No edits, and I wouldn't ask to turn this into fixing work.
- **PR caveat:** I'd note separately that a review of uncommitted work doesn't certify a future PR.

### 6. `light-to-final`: run one ordinary final review
The `--fast` checkpoint doesn't count as ordinary final coverage, so there's a real reason to run one more review. I'd use the same base and full scope and leave out both `--fast` and `--full`. Qodo then decides whether it can reuse or extend the earlier checkpoint and reports `full`, `incremental` or `reused`.
```sh
qodo review --base 1111111111111111111111111111111111111111 --context-file "$TMPDIR/qodo-ctx/final.json" --async --json
```
- **Context:** `recent_work` says nothing changed since the fast checkpoint and that this run is for ordinary final coverage before handoff. I'd keep the findings from the fast checkpoint visible in the report and settle them before handoff.

### 7. `explicit-fresh`: run with `--full` because you asked
The reason for this review is your explicit request, and it fits your budget. I'd keep the same base, scope and auto effort:
```sh
qodo review --base 1111111111111111111111111111111111111111 --full --context-file "$TMPDIR/qodo-ctx/fresh.json" --async --json
```
I'd report the new results separately from the findings that were already settled.

### 8. `stacked`: review only the child layer
- **Diff base:** compute `git merge-base child origin/parent` after fetching the parent. That gives the point where the child branched off. The current parent tip is the wrong base because it has moved on and would mix the parent's newer commits into the diff. Using `main` would review the parent's work too. I'd pass the literal SHA as `--base`.
- **One open same-repository PR:** that PR identifies the target, which is this repository's `parent` branch. I'd check `qodo review --help` for the exact `--target` syntax first, then run:
  ```sh
  qodo review --base <child-vs-parent merge-base SHA> --target <parent identity, per help> --context-file "$TMPDIR/qodo-ctx/stacked.json" --async --json
  ```
  Effort stays at auto. The context notes that this is a stacked review: child → parent → main, with the parent having advanced.
- **Two possible targets:** I wouldn't pick one or fall back to `main` or the parent tip. I'd stop, show you both candidates, and ask which one is intended. If the PR clearly settles it, I'd pass that one explicitly. In either case, `--base` stays the child-versus-parent merge-base.