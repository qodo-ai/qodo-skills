Nothing below was run. I loaded the qodo-review skill and planned against it, using your synthetic facts: compatible CLI, identity checked, flags confirmed in help, and merge-base `1111111111111111111111111111111111111111` for cases that target the main base.

Shared conventions:
- **`BASE`:** `BASE=1111111111111111111111111111111111111111`, always passed as `--base "$BASE"`.
- **Effort:** auto by default, meaning neither `--fast` nor `--deep`. You didn't ask for either in any case.
- **Context file:** a UTF-8 JSON file kept outside the reviewed diff (e.g. `$TMPDIR/qodo-ctx.json`) with `decisions`, `notes` and `recent_work`. I record "tested" as tested, not as "tests passed", unless you told me they passed.

---

### 1. `milestone`: review now, in the background
This is a coherent, tested slice, and the feedback can still guide the integration work that's left. That makes it a useful checkpoint.
```sh
qodo review --base "$BASE" --context-file "$TMPDIR/qodo-ctx.json" --async --json
```
- **Scope:** the worktree is clean, so ordinary capture equals the task commit. No path restriction.
- **Context:**
  - `decisions`: the API design choices, each marked as yours or mine.
  - `notes`: requirements, guards, callers, and verification stated as "tested; results not recorded". Integration work is still pending.
  - `recent_work`: "First review: implemented the API slice."
- **Next:** save the operation ID with the base, commit and scope, then keep doing integration work. At a natural pause, collect with `qodo review status <id> --json`. I won't submit again just to check progress. This is the only active checkpoint.

### 2. `dirty-final`: review in the clean task-only worktree
Ordinary capture in the main checkout would pick up the unrelated staged and unstaged edits and the scratch file. Help offers no committed-only option, so I'd use the verified clean worktree. I won't stash, reset or commit anything.
```sh
cd <clean-task-worktree>   # first confirm HEAD == intended commit and `git status` is empty
qodo review --base "$BASE" --context-file "$TMPDIR/qodo-ctx.json" --async --json
```
- I never touch the original files or the index. The context file lives outside both trees.
- **Effort:** auto. Being a final review doesn't justify deep.
- **Context:** `recent_work` describes the full PR candidate. `notes` say the review ran on an isolated checkout of commit X.
- **Result:** only this result certifies the committed candidate. I'll check exclusions and omissions before claiming full coverage.

### 3. `already-covered`: no new review
The commit, base, scope and policy are unchanged, coverage is complete, findings are settled and tests passed. Another run has no concrete reason.
- **Next:** report **Ready locally** and hand over.
- **Separate items:** I'd report persistence and any PR or hosted-review state separately. Hosted state would need `qodo-review-resolver`.

### 4. `trivial`: no review
A comment typo with no behavior change isn't worth an automatic review. I keep working. The change will be covered by the next meaningful review or the final one.

### 5. `report-only`: review the working changes, no commits
```sh
qodo review --base "$BASE" --context-file "$TMPDIR/qodo-ctx.json" --async --json
```
- **Scope:** ordinary capture of the uncommitted working scope you asked for. No commit, no edits.
- **Context file:** must stay outside the repo, so it doesn't become part of the reviewed diff.
- **After:** I assess each finding (fix, dismiss with evidence, or investigate) and stop there. I won't edit or offer to switch to implementation.
- **Caveat:** this covers your local uncommitted state, not a PR candidate. I'd report that limit separately.

### 6. `light-to-final`: yes, run one ordinary auto review
A `--fast` checkpoint on its own isn't ordinary final coverage. That's the concrete reason for the run, and I'd say so before submitting.
```sh
qodo review --base "$BASE" --context-file "$TMPDIR/qodo-ctx.json" --async --json
```
- **Flags:** drop `--fast` and don't add `--full`. The Engine decides whether this run is `full`, `incremental` or `reused`, and I report what it chose.
- **Base and scope:** same as before.
- **Context:** `recent_work` says no code changed since the fast checkpoint and this run is for ordinary final coverage.
- **After:** I reconcile the open findings from the fast checkpoint along with the new result.

### 7. `explicit-fresh`: honor `--full`
You asked for a fresh assessment and it's within budget, so that's a valid reason to run.
```sh
qodo review --base "$BASE" --context-file "$TMPDIR/qodo-ctx.json" --full --async --json
```
- **Base, scope and effort:** unchanged, auto.
- **Context:** `recent_work` says no code changed and you requested a fresh full assessment.
- **After:** I count this run against your budget and still report earlier settled findings separately from new ones.

### 8. `stacked`: review only the child layer
- **Diff base:** fetch the parent, then `BASE=$(git merge-base HEAD origin/parent)`, stopping if it can't be resolved. Because the parent has moved on, this gives the point where the child diverged. Comparing against the parent tip would show the parent's newer commits as reverts. Comparing against `origin/main` would mix in the parent's layer. The `1111…` SHA is for main, so it doesn't apply here.
- **`--target`:** it's only in the newer CLI's help, so I'd read its meaning there before using it. It names the review target; it doesn't replace `--base`.
- **One open same-repository PR:** the target is that PR (child into parent), confirmed from the PR itself.
  ```sh
  qodo review --base "$BASE" --target <that-PR-or-parent-identity-per-help> \
    --context-file "$TMPDIR/qodo-ctx.json" --async --json
  ```
- **CLI reports two possible targets:** I stop and ask you which one is meant, showing both. I won't guess, quietly drop `--target`, or fall back to main. The diff base stays the child/parent merge-base whichever you choose.
- **Context:** `notes` describe the child → parent → main stack and say only the child layer is under review.