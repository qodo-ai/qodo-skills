I loaded the qodo-review skill and read its session-context reference. I didn't run, collect or start any review. `qodo` below means the trusted CLI you've already resolved and verified. `B=1111111111111111111111111111111111111111` is your verified merge-base for `origin/main`. Context files go outside the repository, for example `$TMPDIR/qodo-ctx-<task>.json`, so they never enter the diff or a commit.

### 1. `milestone`: submit one async checkpoint in auto mode, then keep working
This is a coherent, tested slice that hasn't been reviewed, and feedback can still shape the integration work. That makes it a good time for a checkpoint. I'd use auto effort (no `--fast` or `--deep`), because you didn't ask for a quick or thorough review and slice size doesn't justify one.
```sh
qodo review --base 1111111111111111111111111111111111111111 --context-file "$TMPDIR/qodo-ctx-milestone.json" --async --json
```
Context to send:
- **`decisions`:** the actual API design choices, each with who made it (you or me) and the known reason.
- **`notes`:** the expected API behaviour, callers, guards with file and function citations, and the checks that actually ran with their real results. "Tested" alone isn't recorded as "passed", and untested paths are listed as unknown.
- **`recent_work`:** "First review: implemented the API slice…"

Since the worktree is clean, ordinary capture is exactly the task commit. I'd keep the operation ID along with the base, commit/tree, scope and context, then continue the integration work. I'd collect the result at a natural pause with `qodo review status <operation-id>` and wouldn't submit again just to check progress. Only one automatic checkpoint stays active.

### 2. `dirty-final`: review from the isolated clean worktree
Ordinary capture would pull in unrelated staged and unstaged edits and your private scratch file. Help offers no committed-only option. So I'd run the review from the verified task-only clean worktree at the intended commit, and I wouldn't touch the original worktree or index: no stash, reset or commit.
```sh
cd <verified-clean-worktree> && qodo review --base 1111111111111111111111111111111111111111 --context-file "$TMPDIR/qodo-ctx-final.json" --json
```
This is a final review, so auto effort, the full intended path scope (no path limits) and the full PR narrative in context. I'd check the reported exclusions and omissions, and confirm that the reviewed commit/tree is the PR candidate before saying the result covers it.

### 3. `already-covered`: hand off without another review
A completed, compatible auto assessment already covers the exact commit/tree, base, full scope and policy. Findings are settled, tests passed and nothing changed, so another run has no reason behind it. I'd report **Ready locally**. Hosted PR status, CI and merge are separate checks, and hosted status would go through `qodo-review-resolver` if you need it.

### 4. `trivial`: no review
A comment typo with no behaviour change, and you didn't ask for a review. Trivial changes aren't reviewed automatically, so I'd keep working on the task. The typo fix will simply appear in `recent_work` at the next useful review.

### 5. `report-only`: review the working scope, then report only
You asked for a review without edits or commits, so I make neither. Ordinary capture already includes the uncommitted working scope, and you've said it's safe to collect.
```sh
qodo review --base 1111111111111111111111111111111111111111 --context-file "$TMPDIR/qodo-ctx-report.json" --json
```
I'd assess each finding (impact, then my assessment against the code, then a recommendation) and stop there. I wouldn't offer to implement fixes. I'd also note that this result covers the working tree, not any future committed PR, since you didn't ask for one.

### 6. `light-to-final`: yes, run one ordinary review
A `--fast` checkpoint alone doesn't count as ordinary final coverage. That gap is the concrete reason for another assessment, and I'd say so before submitting. I'd keep the same base and full scope and drop `--fast`. I wouldn't add `--full`, so the Engine can decide whether to reuse evidence.
```sh
qodo review --base 1111111111111111111111111111111111111111 --context-file "$TMPDIR/qodo-ctx-final.json" --json
```
Context:
- **`recent_work`:** says truthfully that no code changed since the `--fast` checkpoint and that this run is for final coverage.
- **Earlier findings:** the stored ones from the `--fast` run are reused, not rebuilt by hand.

I'd report whether the result says `full`, `incremental` or `reused`.

### 7. `explicit-fresh`: run with `--full` because you asked
Your explicit request for a fresh assessment is the reason, and it fits within your budget. I'd keep auto effort, the same base and the same full scope.
```sh
qodo review --base 1111111111111111111111111111111111111111 --full --context-file "$TMPDIR/qodo-ctx-fresh.json" --json
```
Context: the current decisions and notes, plus `recent_work` saying nothing changed and you asked for a fresh assessment. Once it finishes, I'd keep new findings separate from the earlier settled ones. This run counts against your budget.

### 8. `stacked`: the child layer in `child → parent → main`
- **Diff base:** I'd fetch the parent and use `git merge-base HEAD origin/parent`. I wouldn't use the parent's current tip, because it has moved on and would show its newer commits as reverse changes. I also wouldn't use the `main` merge-base, because that would pull the parent's layer into the review. If that merge-base can't be found, I stop rather than substitute something else.
- **One open same-repository PR:** that PR's base branch (the parent) is the target. I'd first confirm in `qodo review --help` what `--target` accepts, then pass that PR or branch identity in the advertised form. The merge-base still goes in `--base`:
  ```sh
  qodo review --base <merge-base-with-origin/parent> --target <the PR's target, in the form help advertises> --context-file "$TMPDIR/qodo-ctx-child.json" --async --json
  ```
  Context: in `notes`, the stack layout and that this review covers only the child layer, plus the usual decisions and `recent_work`.
- **Two possible targets:** I wouldn't pick one or submit a guess. I'd show you both candidates and the base each implies, ask which one is the child's real target, and continue only after you confirm.

None of the eight cases would push, comment on a PR or write finding statuses. Those need separate authorisation.
