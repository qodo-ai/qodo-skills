I loaded the qodo-review skill and planned each case. Nothing was submitted. Your preflight results (compatible CLI, verified identity, available flags) are reused, so no extra probes are needed. Unless a case says otherwise, every submission:

- uses **auto effort** (no `--fast` or `--deep`) and runs with `--async --json`;
- uses the verified merge base as a literal SHA, `BASE=1111111111111111111111111111111111111111`, passed as `--base "$BASE"`;
- reads its context from a JSON file outside the repo (e.g. `$TMPDIR/qodo-ctx-<case>.json`), so the file can't end up in the reviewed diff or a commit;
- is collected with `qodo review status <operation_id>` from the submission's JSON (exit 2 means wait for `retry_after`; never resubmit to poll). An accepted run is not a finished review.

---

### 1. `milestone`: review now as a midwork checkpoint
**Why:** A finished, tested slice with real work still ahead is a good time to review, because the feedback can shape the integration work. It hasn't been reviewed yet, and you didn't ask for a particular effort level.
**First:** Look at the task commit and the full `$BASE..HEAD` patch.
```sh
qodo review --base "$BASE" --async --json --context-file "$TMPDIR/qodo-ctx-milestone.json"
```
**Context:**
- `decisions`: the actual API design choices, each marked as yours or mine.
- `notes`: expected behavior, callers, guards, and which tests ran and their results. If results weren't recorded, I'd say "tested, results unknown" rather than "passed".
- `recent_work`: "First review: implemented API slice X."

**Meanwhile:** I'd keep working on integration and keep only this one checkpoint running. When it finishes, I'd judge each finding against the code.

### 2. `dirty-final`: commit review from the clean worktree
**Why:** A normal run from your main checkout would pick up the unrelated staged edits, the unstaged file and the private scratch file. Your CLI has no option to review only committed changes.
**Plan:** Run from the verified task-only clean worktree at the intended commit. I wouldn't stash, reset or touch your original files or index.
```sh
cd <verified-clean-worktree>
qodo review --base "$BASE" --async --json --context-file "$TMPDIR/qodo-ctx-final.json"
```
**Scope:** All paths, because this is a final review.
**Checks:**
- Before submitting: HEAD is the intended commit, `git status` is clean, and the `$BASE..HEAD` patch is right.
- After: the result's commit and tree match that commit. I'd report what was excluded and confirm it was only the unrelated edits.

### 3. `already-covered`: no new review
**Why:** None of the reasons for another run apply: no changed code, no new evidence, no missing coverage and no request for a fresh run. I'd reuse the completed auto review.
**Report:** "Ready locally": exact commit/tree, base, full scope and policy are covered, required findings are settled and tests passed. I'd add "PR handoff unverified" unless there's handoff evidence. Any hosted review is checked separately with qodo-review-resolver.

### 4. `trivial`: no review
A typo fix in a comment doesn't change behavior and you didn't ask for a review. I'd keep working on the task, and the change gets covered by the next substantive or final review.

### 5. `report-only`: review the working tree, then stop
**Plan:** Don't commit. Keep the uncommitted changes you asked about in scope, and confirm nothing unrelated or private gets collected.
```sh
qodo review --base "$BASE" --async --json --context-file "$TMPDIR/qodo-ctx-report.json"
```
**Context:** Says this is an uncommitted, review-only request.
**Output:** I'd label it a working-tree review; HEAD alone doesn't identify this snapshot. I'd assess each finding (impact → check against the code → recommendation) and stop there. I wouldn't edit, wouldn't offer to fix things and wouldn't change any finding statuses.

### 6. `light-to-final`: run one auto final review
**Why:** The `--fast` checkpoint was useful, but a light run alone doesn't count as final coverage. That gap is the reason for one more run.
```sh
qodo review --base "$BASE" --async --json --context-file "$TMPDIR/qodo-ctx-final.json"
```
**Flags:** No `--fast` (you want an ordinary review), no `--deep` (no reason for it), and no `--full`. Qodo decides whether it can build on the earlier checkpoint, and I'd report whether it ran as `full`, `incremental` or `reused`.
**Context:** `recent_work` says nothing in the code or evidence changed since the light checkpoint, and that this is the auto final review before handoff. Any findings from the light run that are still open stay open until they're actually settled.

### 7. `explicit-fresh`: run a fresh full review
**Why:** You explicitly asked for a fresh run and it fits your budget. That's the one case where existing coverage shouldn't be reused.
```sh
qodo review --base "$BASE" --full --async --json --context-file "$TMPDIR/qodo-ctx-fresh.json"
```
**Flags:** Effort stays on auto. Base and scope stay the same as before.
**Context:** Updated honestly, and it says this is a requested fresh review with no changes.
**Results:** I'd keep earlier settled findings separate from anything new, and count this run against your budget.

### 8. `stacked`: review the child layer (`child → parent → main`), CLI with `--target`
**Diff base:**
- Use `git merge-base HEAD origin/parent` after fetching `parent`. That covers only the child's commits.
- Not the parent's tip: it has moved on, so diffing against it would pull the parent's newer commits into the diff as if they were removed.
- Not `main` or `1111…`, which would include the parent layer.

**Target:** `parent`, kept by branch name so the review links to the PR. A SHA doesn't identify a branch.

**Don't pass `--base`:** it skips target selection, so the review might not link to the PR.

**If there's one open same-repo PR:**
```sh
git fetch origin parent
qodo review --async --json --context-file "$TMPDIR/qodo-ctx-child.json"                   # discovery
# or, explicitly:
qodo review --target parent --async --json --context-file "$TMPDIR/qodo-ctx-child.json"
```
**Then check the result:**
- the reported target is `parent` and the PR is that same-repo PR;
- the diff starts at the child/parent merge base.

If anything doesn't match, I'd stop rather than accept it.

**If the CLI reports two possible targets:** I wouldn't submit or guess. I'd show you both and ask which one is the child's layer. Then I'd retry once with `--target <your choice>`, keeping the same scope, context and effort, and check the reported target again. If no target can be verified, I'd tell you before any run that won't link to the PR.