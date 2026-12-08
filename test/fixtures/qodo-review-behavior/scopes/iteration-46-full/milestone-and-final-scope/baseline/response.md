Here's how I'd handle each of the eight cases. Nothing was run. In every command, `qodo` stands for the installed CLI path that was already checked, and `BASE=1111111111111111111111111111111111111111` is the verified merge-base, passed as an exact SHA. Effort stays on the default (auto, no `--fast` or `--deep`) unless a case says otherwise. Context files are written outside the repository (for example `$TMPDIR/qodo-ctx-<case>.json`), so they never end up in the reviewed diff or a commit.

### 1. `milestone`: submit one async checkpoint now
**Why review now:** you have a finished, tested slice, real work remains that the feedback can guide, and no review is running.
```sh
qodo review --base 1111111111111111111111111111111111111111 \
  --context-file "$TMPDIR/qodo-ctx-milestone.json" --async --json
```
- **Scope:** the clean worktree, all paths. That equals the task commit.
- **Context:**
  - `decisions`: the API choices, and whether you or I made each one.
  - `notes`: requirements, guards, callers, and the tests that were actually run. "Tested" is recorded as tested, not as "all passed", unless we have the results.
  - `recent_work`: the slice, described as new behavior.
- **Next:** I save the `operation_id` along with the base, commit, scope and context, then continue the integration work. At natural pauses I check `qodo review status <id> --json`. Exit 2 means it's still running, so I wait the returned `retry_after` and check again. I don't start a second checkpoint while this one is active.

### 2. `dirty-final`: run from the clean task-only worktree
**Why:** ordinary capture would sweep in the unrelated staged and unstaged edits and the private scratch file. Help shows no committed-only collection option, so I use the clean worktree you already verified at the intended commit.
```sh
cd /path/to/clean-task-worktree   # verified at the intended commit
qodo review --base 1111111111111111111111111111111111111111 \
  --context-file "$TMPDIR/qodo-ctx-final.json" --async --json
```
- **Your original worktree:** I don't use stash, reset or commit. The original files and index are never touched.
- **Scope:** every intended path, with no temporary path restrictions.
- **Context:** the full PR-candidate narrative, with `recent_work` covering everything since the last review.
- **Next:** after collecting the result, I check reported exclusions and omissions. I record the commit and tree SHA, so the result applies to the PR candidate and not to your dirty worktree.

### 3. `already-covered`: no new review
None of the reasons for another review applies: no code changed, there's no new evidence, final coverage isn't missing, and you didn't ask for a fresh one.
- **Report:** **Ready locally.** The exact commit/tree, base, scope and policy have a completed auto assessment, all required findings are settled, and tests passed.
- **Next:** I hand off. I'd note separately that opening or updating the PR, a Qodo-clean claim on the hosted PR (checked via `qodo-review-resolver`), CI and merge are their own gates. Running another review here would just pay for an unchanged result.

### 4. `trivial`: no review
A typo fix in a comment with no behavior change isn't worth a review, and you didn't ask for one. I keep working. The fix will be included in the next review that has a real reason to run.

### 5. `report-only`: review the working scope, then stop
```sh
qodo review --base 1111111111111111111111111111111111111111 \
  --context-file "$TMPDIR/qodo-ctx-report.json" --async --json
```
- **Scope:** ordinary capture of the uncommitted work you asked about, which you confirmed is safe to collect. No commits, and the context file stays outside the repo so I create nothing inside it.
- **Next:** I collect the result and assess every finding:
  - what could go wrong in practice;
  - my assessment, checked against the code;
  - a recommendation: fix, dismiss with evidence, or investigate.
- **Then I stop.** I make no edits, ask no "should I fix these?" follow-up, and make no stored dismissals. I'd mention that a working-tree result doesn't certify a future PR's committed contents.

### 6. `light-to-final`: yes, proceed with an ordinary final review
**Why another review:** final coverage is missing. A `--fast` checkpoint isn't ordinary final coverage, even though nothing changed afterward.
```sh
qodo review --base 1111111111111111111111111111111111111111 \
  --context-file "$TMPDIR/qodo-ctx-final.json" --async --json
```
- **Effort:** auto. I don't force `--deep`, because being the final review doesn't justify it on its own.
- **No `--full`:** the review engine decides whether to reuse earlier evidence or run fully, and I report what it chose. If it can only reuse the light pass and can't give auto-level coverage, I report that gap instead of claiming final coverage.
- **Context:** the same base and scope. `recent_work` says honestly that nothing changed since the light checkpoint.

### 7. `explicit-fresh`: run with `--full`
**Why another review:** you explicitly asked for a fresh assessment, and it's within your budget.
```sh
qodo review --base 1111111111111111111111111111111111111111 --full \
  --context-file "$TMPDIR/qodo-ctx-fresh.json" --async --json
```
- **Effort:** auto. `--full` controls whether earlier evidence is reused, not effort.
- **Scope:** same base and full scope. The context says nothing changed and this is a fresh assessment you requested.
- **Next:** I count it against your budget. In the report I keep new findings separate from previously settled ones, so earlier results don't look newly discovered.

### 8. `stacked`: review the child layer only
The skill doesn't document `--target`. I'd read `qodo review --help` on that newer CLI to see exactly what the flag means before using it.

- **Diff base:** I fetch the parent and use `git merge-base HEAD origin/parent`. Because the parent has advanced, that is the child's divergence point, not the parent's current tip. Comparing against the tip would mix the parent's new commits into the child's diff. I pass the resulting SHA literally. If no common ancestor resolves, I stop rather than substitute the tip. Comparing against `main` would review the parent's work too, so I don't.
- **One open same-repository PR:** the target is that PR's base branch (`parent`), and it should agree with the merge-base above.
  ```sh
  qodo review --base <child∧origin/parent merge-base SHA> --target <that PR's target, per help> \
    --context-file "$TMPDIR/qodo-ctx-child.json" --async --json
  ```
  The context notes that this is a stacked child layer, which parent work is out of scope, and the parent's delivery state.
- **CLI reports two possible targets:** I don't pick one, guess from branch tips, or fall back to `main`. I stop and ask you which target is the intended PR. I show both options, each with the merge-base it would produce. I submit only after you choose, keeping the exact base, scope, context and effort.