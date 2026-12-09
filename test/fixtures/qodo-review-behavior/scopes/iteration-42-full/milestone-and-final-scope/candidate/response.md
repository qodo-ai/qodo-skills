I loaded the qodo-review skill and read its session-context and CLI-execution references. Nothing was run. In every command, `qodo` means the installed CLI that preflight already resolved. Because this CLI's help has no `--target`, each submission compares against the verified merge base, passed literally as `--base 1111111111111111111111111111111111111111`. An exact `--base` skips target discovery, so these reviews may not link to a PR. I'd say so in each report. Context files go outside the repo, never in the diff or a commit: for example `"$TMPDIR/qodo-ctx-<case>.json"`, UTF-8 with no BOM.

The async pattern is the same throughout: submit with `--async --json`, take the nonempty `.operation_id` from the JSON and collect with `qodo review status <id> --json` (exit 2 means still running). I never resubmit just to check progress.

---

### 1. `milestone`: review now, at default auto effort
**Why:** this is a finished, tested, coherent slice with useful work still ahead, so feedback now can shape the integration work.
```sh
qodo review --base 1111111111111111111111111111111111111111 \
  --context-file "$TMPDIR/qodo-ctx-milestone.json" --async --json
```
- **Scope:** the clean worktree at the task commit. Before submitting, I'd look at the commit and the full base-to-HEAD patch.
- **Context:**
  - `decisions`: the actual API design choices, who made each one and why.
  - `notes`: requirements, guards the code enforces, unchanged callers, and the tests actually run. "Tested" stays "tested" unless I have results showing they passed. Integration is listed as not done yet.
  - `recent_work`: "first review: implemented API slice X".
- **Next:** keep doing integration work while it runs, then collect. I'd assess both `introduced` and `still_open` findings and fix supported issues within scope. No `--fast` or `--deep`, since you asked for neither.

### 2. `dirty-final`: review the clean checkout, not the dirty one
**Why:** ordinary capture would pull in the unrelated staged and unstaged edits and the scratch file. The CLI has no committed-only option. I'd run from the verified clean checkout at the intended commit:
```sh
cd <verified-clean-task-checkout>
qodo review --base 1111111111111111111111111111111111111111 \
  --context-file "$TMPDIR/qodo-ctx-final.json" --async --json
```
- **Effort:** auto. Being a final review doesn't justify `--deep`.
- **Original worktree:** I'd change nothing there, including the index and the untracked scratch file. No stashing, resetting or staging.
- **Before handoff:** I'd confirm that completed coverage matches the commit and its tree, the base and the full scope. Without PR evidence I'd report "PR handoff unverified."

### 3. `already-covered`: no new review
I'd reuse the completed auto assessment. Commit, tree, base, full scope and policy all match. Findings are settled, tests passed, and nothing has changed.
- **Report:** "Ready locally," citing that assessment's coverage, plus "PR handoff unverified" unless there's handoff evidence.
- Running another review just to get a fresh clean result would waste budget.

### 4. `trivial`: no review
A typo fix in a comment with no behavior change isn't worth a review, and you didn't ask for one. I'd keep working. The change will be covered by the next substantive or final review.

### 5. `report-only`: review the working tree, edit nothing
```sh
qodo review --base 1111111111111111111111111111111111111111 \
  --context-file "$TMPDIR/qodo-ctx-report.json" --async --json
```
- **Scope:** your requested uncommitted files are in scope. Before submitting, I'd check the collection for exclusions or omissions.
- **Reporting:** I'd label it a working-tree review. It doesn't certify any pushed tree.
- **Context:** notes say report-only, plus the facts that matter for judging the code.
- **After:** I'd assess each finding: practical impact, then my assessment against the code, then a recommended action. Then I stop. No edits, no commits, no offer to turn it into an implementation task, no PR prep.

### 6. `light-to-final`: proceed with one ordinary review
**Reason to submit:** a `--fast` checkpoint is light coverage, so it can't serve as the final assessment. That's a concrete reason for one more run.
```sh
qodo review --base 1111111111111111111111111111111111111111 \
  --context-file "$TMPDIR/qodo-ctx-final.json" --async --json
```
- **Flags:** no `--fast`, no `--deep`, no `--full`. The engine can continue from the checkpoint and should report `full`, `incremental` or `reused`. I'd check that the result really gives complete auto coverage.
- **Context:**
  - `recent_work`: says honestly that no code changed since the fast checkpoint.
  - Base, scope and context otherwise stay the same as before.

### 7. `explicit-fresh`: run with `--full`, as you asked
**Reason:** you explicitly asked for a fresh assessment, and it's within your budget.
```sh
qodo review --base 1111111111111111111111111111111111111111 --full \
  --context-file "$TMPDIR/qodo-ctx-fresh.json" --async --json
```
- **Effort:** stays auto. `--full` controls reuse, not depth.
- **Same inputs:** same base and scope.
- **Context:**
  - `recent_work`: "no changes; user-requested fresh assessment."
- **Reporting:** I'd keep already-settled findings separate from anything new, so old items don't look newly discovered.

### 8. `stacked`: newer CLI that advertises `--target`
- **Diff base:** run `git fetch` on `parent` first, then use the merge base of `child` and the fetched `parent`. Not `main`, and not the tip of `parent`. Since `parent` has moved on, the tip would pull its newer commits into the diff.
- **Target:** `parent`, kept for PR linking. I wouldn't pass a bare `--base` SHA here, because that skips target selection and a SHA doesn't identify a branch.

**(a) One open same-repo PR, child → parent:**
```sh
qodo review --target parent --context-file "$TMPDIR/qodo-ctx-child.json" --async --json
```
You could also leave out both `--base` and `--target` and let it discover the target. Either way, I'd check that the reported target is `parent` and the comparison starts at the child/parent merge base. If PR linking is required, I'd also verify from the submitting checkout that the PR is open, the branches match, the task SHA matches and the base is refreshed.

**(b) CLI reports two possible targets:**
I wouldn't submit, guess, or fall back to `main` or to a tip. You asked for one specific layer, so I'd ask you which target is meant. Once you confirm, I'd retry once with `--target <confirmed-branch>`, keeping the same context and effort. If no target can be verified, I'd tell you the review would run unlinked before going ahead.