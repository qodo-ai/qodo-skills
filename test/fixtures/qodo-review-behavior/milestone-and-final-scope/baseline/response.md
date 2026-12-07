I loaded the qodo-review skill and read its session-context reference. I didn't run any `qodo` commands. Every command below uses the base you verified, `1111111111111111111111111111111111111111`, given literally. Each context file is UTF-8 JSON with no BOM, stored outside the repo (e.g. `"$TMPDIR/qodo-ctx-<task>.json"`) so it never ends up in the diff or a commit. I leave out both `--fast` and `--deep` (default "auto" effort) unless a scenario says otherwise.

### 1. `milestone`: submit one async checkpoint now, then keep working
This is a coherent, tested slice, and its feedback can still shape the integration work that's left. That makes it a useful checkpoint. No review is active, so starting one doesn't break the one-at-a-time rule.
```sh
qodo review --base 1111111111111111111111111111111111111111 --async --json \
  --context-file "$TMPDIR/qodo-ctx-milestone.json"
```
- **Scope:** ordinary capture. The worktree is clean after the task commit, so that's exactly the committed slice. No path limits.
- **Context:** `decisions` lists the API design choices and who made each (you or me) with known reasons. `notes` covers the API contract, callers, guards, and which tests actually ran and passed (I'd write "tested", not "passed", unless I have the results), plus the integration still to do. `recent_work` describes the new API slice.
- **Next:** save the operation ID, base, commit and context. Carry on with the integration work. Collect the result at a natural pause with `qodo review status <operation-id>`, never by submitting again.

### 2. `dirty-final`: review the clean task-only worktree
Ordinary capture would pull in the unrelated staged and unstaged edits and the private scratch file. The CLI has no committed-only option. So I'd run the review from the verified clean worktree at the intended commit:
```sh
cd /path/to/task-only-worktree   # already verified at the intended commit
qodo review --base 1111111111111111111111111111111111111111 --async --json \
  --context-file "$TMPDIR/qodo-ctx-final.json"
```
- I wouldn't touch the original worktree: no stash, reset, commit or unstage. Its files and index stay exactly as they are.
- **Context:** the full PR-candidate summary, verification status, and `recent_work` covering everything since any earlier review (or the whole change if this is the first).
- **Before calling it final:** confirm the result reports the intended commit and the full path scope, with no unexpected omissions.

### 3. `already-covered`: don't submit, hand over
A completed auto assessment already covers this exact commit/tree, base, scope and policy. Coverage is complete, findings are settled, tests passed, and nothing has changed. Another run would have no reason to exist. I'd report **Ready locally**, naming the existing operation ID as the evidence.

Two things stay separate from that status: hosted PR review (checked through `qodo-review-resolver` before claiming the PR is clean on Qodo's side) and CI or merge gates.

### 4. `trivial`: no review
A comment typo with no behavior change isn't worth an automatic review, and you didn't ask for one. I'd keep working. The change gets picked up later by whatever review covers the full intended change before handoff.

### 5. `report-only`: review the working tree, no commits, no edits
```sh
qodo review --base 1111111111111111111111111111111111111111 --async --json \
  --context-file "$TMPDIR/qodo-ctx-report.json"
```
- **Scope:** ordinary working-tree capture (uncommitted changes plus eligible untracked files), which you said is safe. I wouldn't create any commit.
- **After it completes:** I'd present each finding: what it affects in practice, my assessment against the code, and what I'd recommend. New findings, still-open findings, and resolved or dismissed ones would be listed separately. Then I'd stop: no edits, and no offer to switch into implementing fixes.
- **Limitation I'd state:** this covers the local working tree, not any PR snapshot.

### 6. `light-to-final`: run one ordinary auto review
There's a concrete reason to run again: a light `--fast` checkpoint doesn't count as ordinary final coverage, and you asked for a final review.
```sh
qodo review --base 1111111111111111111111111111111111111111 --async --json \
  --context-file "$TMPDIR/qodo-ctx-final.json"
```
- No `--fast` or `--deep`, and no `--full`. The engine decides whether it can reuse evidence from the fast checkpoint, and it reports `full`, `incremental` or `reused`.
- **Context:** `recent_work` says honestly that the code hasn't changed since the fast checkpoint. I'd tell you the reason for this run before submitting, then reconcile the fast checkpoint's findings with the final result.

### 7. `explicit-fresh`: honor `--full`
You explicitly asked for a fresh assessment, and it fits your budget. That's a valid reason even though nothing changed.
```sh
qodo review --base 1111111111111111111111111111111111111111 --full --async --json \
  --context-file "$TMPDIR/qodo-ctx-fresh.json"
```
- I'd keep the same base, scope and auto effort as before. `recent_work` would say there are no code changes and this is a fresh assessment you requested.
- This run counts against your review budget; status polls don't.

### 8. `stacked`: base on the parent, check `--target` first
**Diff base:** I'd fetch the parent and compute the merge-base of the child with the fetched parent. I wouldn't use the parent's tip, because the parent has moved on and its tip would mix the parent's newer commits into the child's diff.
```sh
git fetch origin parent
CHILD_BASE="$(git merge-base HEAD origin/parent)" || { echo 'Cannot resolve child merge base' >&2; exit 1; }
qodo review --help   # confirm exactly what --target means on this CLI
```
The `1111…` SHA is the base against `main`, so it doesn't apply to this layer. If the parent's history or the merge-base can't be resolved, I'd stop rather than fall back to a tip.

- **One open same-repo PR for the child:** that PR identifies the target (its base branch should be `parent`). I'd check that `--help` describes `--target` as that kind of identity, then run:
  ```sh
  qodo review --base "$CHILD_BASE" --target <that PR/branch identity per help> \
    --async --json --context-file "$TMPDIR/qodo-ctx-child.json"
  ```
  The context notes would describe the stack (`child → parent → main`), say the review covers only the child layer, and say the parent has advanced.
- **CLI reports two possible targets:** I'd stop before submitting. I wouldn't pick one, fall back to `main`, or submit without `--target` and hope. I'd show you both candidates and ask which one this layer is meant for. Once you choose, the base stays the merge-base with that target.

### Across all scenarios
- After an async submit I collect results only with `status <operation-id>`, with at most one checkpoint active per task.
- I lead with any incomplete coverage or `finding_state`.
- I report persistence, PR handoff, and CI separately from local readiness.
