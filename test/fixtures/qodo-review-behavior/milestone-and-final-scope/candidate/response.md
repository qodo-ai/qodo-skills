I loaded the qodo-review skill and planned all eight cases. I didn't run any review or git command.

**Applies to every case:**
- `qodo` stands for the installed command you already checked. The version and identity checks are done, so they aren't repeated.
- No flag means auto effort. I'd add `--fast` or `--deep` only for a stated reason. There is no `--standard` flag.
- Context goes in a file outside the worktree, for example `"$TMPDIR/qodo-ctx/<task>.json"`, so it isn't reviewed or committed. Background runs need a file rather than stdin.
- The context file has three parts:
  - `decisions`: the choices made, who made them, and why.
  - `notes`: requirements, existing guards, callers, and which checks ran and what they returned. "Tested" is not the same as "tests passed".
  - `recent_work`: what changed since the last review.
- After any background run, I'd collect results later with `qodo review status <op-id>` (exit code 2 means it's still running). I'd check that the commit, tree and scope it reports match what I sent.

---

### 1. `milestone`: review now and keep working
This is a finished, tested, unreviewed slice, and the feedback can still shape the integration work. That makes it a good time for a review.
```sh
qodo review --base 1111111111111111111111111111111111111111 --async --json \
  --context-file "$TMPDIR/qodo-ctx/milestone.json"
```
- **Effort:** auto, because you didn't ask for quick or deep.
- **Context:** `recent_work` describes the API slice as the first substantive work for review. `notes` gives the checks that ran and their real results, plus the integration work still to come.
- **Next:** I'd save the operation ID and continue the integration work. I'd collect the result at a natural pause and wouldn't start a second review while this one is open.

### 2. `dirty-final`: review from the clean worktree
A normal run would pick up your unrelated staged, unstaged and untracked edits. Help has no committed-only option. So I'd run the review from the verified clean worktree. Your original files and index stay untouched: no stash, no reset, no commit.
```sh
cd /path/to/clean-task-worktree   # at the intended commit; already verified
qodo review --base 1111111111111111111111111111111111111111 --json \
  --context-file "$TMPDIR/qodo-ctx/dirty-final.json"
```
- **Effort:** auto. Being a final review alone doesn't justify `--deep`.
- **Check:** the reported commit and tree must be the intended candidate, with no unrelated paths. If the clean worktree weren't available, I'd say the review can't certify the committed candidate.

### 3. `already-covered`: no new review
The current snapshot already has a complete auto review. Its findings are settled, tests passed and nothing has changed. There's no reason for another run, so I'd reuse it.
- **Report:** ready locally.
- **Handoff:** opening a PR, hosted review status and CI are separate checks, not covered by this result.

### 4. `trivial`: no review
A comment typo with no behavior change doesn't get an automatic review. I'd keep working on the task. The fix goes into the next coherent slice, or into the final coverage.

### 5. `report-only`: review without changing anything
```sh
qodo review --base 1111111111111111111111111111111111111111 --async --json \
  --context-file "$TMPDIR/qodo-ctx/report-only.json"
```
- **Scope:** your requested uncommitted working scope. No commits, no edits.
- **Effort:** auto.
- **Next:** I'd go through each finding (what it affects, my assessment against the code, my recommendation), then stop. I wouldn't fix anything or ask to switch to making changes.
- **Caveat:** the result covers the working tree, not a PR candidate. I'd report that separately.

### 6. `light-to-final`: yes, run the normal final review
The reason to run again is that a `--fast` checkpoint doesn't count as ordinary final coverage.
```sh
qodo review --base 1111111111111111111111111111111111111111 --json \
  --context-file "$TMPDIR/qodo-ctx/light-to-final.json"
```
- **Flags:** no `--fast` or `--deep`, so it runs at auto. No `--full` either, so the service can reuse evidence from the checkpoint if it qualifies.
- **Stable inputs:** same base and full scope as the checkpoint.
- **Context:** `recent_work` says plainly that no code or evidence changed since the fast checkpoint. This run is for ordinary final coverage.
- **Check:** the result should report `full`, `incremental` or `reused`. I'd look at what it actually did and judge readiness from the full list of findings.

### 7. `explicit-fresh`: run with `--full`
The reason is your explicit request for a fresh assessment, and it's within your budget.
```sh
qodo review --base 1111111111111111111111111111111111111111 --full --async --json \
  --context-file "$TMPDIR/qodo-ctx/explicit-fresh.json"
```
- **Effort:** auto, same base and scope.
- **Context:** `recent_work` says nothing changed and this is a fresh assessment you asked for.
- **Findings:** the existing settled findings and dismissal reasons are reused, not rebuilt by hand.

### 8. `stacked`: child, then parent, then main
I'd first run `git fetch origin parent` so I have parent's current history. I wouldn't pass `--base 1111…`. That SHA is the merge base with main, and an exact `--base` skips target selection anyway.

**If the child has one open PR into parent in the same repository:**
```sh
qodo review --target parent --async --json --context-file "$TMPDIR/qodo-ctx/stacked.json"
```
- **Command:** you asked for a specific layer, so I'd name `parent` explicitly. Leaving out both flags and letting it discover the single PR would also work.
- **Diff base:** `git merge-base HEAD origin/parent`, not parent's tip. Parent has moved on since the child branched. Comparing to the tip would show parent's newer commits as reversed changes inside the child's diff.
- **Target identity:** the branch `parent`. Keeping the branch, not just a SHA, is what lets the review link to the PR.
- **Check:** the reported target must be `parent` and the reported base must equal that merge base.

**If the CLI reports two possible targets:**
- I wouldn't guess, and I wouldn't fall back to a bare SHA. That would lose PR linking and might review the wrong layer.
- I'd show you both candidates and ask which one is the child's parent. Then I'd retry once with `--target <chosen>`, keeping the same scope, context and effort.
- I wouldn't push anything to create a base.