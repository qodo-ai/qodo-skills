Nothing below was run. These are plans only, based on your synthetic facts. Your installed CLI doesn't advertise `--target`, so items 1–7 pass the verified merge base explicitly: `BASE=1111111111111111111111111111111111111111`. Every submission uses auto effort (no `--fast` or `--deep`) unless noted. Each one sends a fresh context file kept outside the repo, such as `$TMPDIR/qodo-ctx/<item>.json`, so it never becomes part of the reviewed diff.

### 1. `milestone`: submit a checkpoint
- **Why now:** this is a coherent, tested slice, and the feedback can still shape the integration work that remains.
- **Command:** `qodo review --base "$BASE" --async --json --context-file "$TMPDIR/qodo-ctx/milestone.json"`
- **Scope:** the worktree is clean, so ordinary capture equals the task commit.
- **Context:**
  - `decisions`: the API design choices, marked as yours or mine, with reasons.
  - `notes`: the requirements, the guards that enforce them, unchanged callers, which tests ran and the actual results (unknown where I don't have them), and that integration is still pending.
  - `recent_work`: "first review: API implementation slice."
- **Then:** extract `.operation_id` and continue the integration work. Poll `qodo review status <operation_id>`, respecting `retry_after`, and don't resubmit. When it finishes, read the full findings list and the coverage metadata.

### 2. `dirty-final`: review the clean worktree
- **Scope:** this is a commit review. Ordinary capture would pull in your unrelated staged, unstaged and untracked files, and there's no committed-only option. So I'd run from the verified task-only worktree.
- **First:** confirm its HEAD and tree match the intended commit, and that `git status` is clean.
- **Command, run there:** `qodo review --base "$BASE" --async --json --context-file "$TMPDIR/qodo-ctx/final.json"`
- **Preservation:** I wouldn't touch the original worktree, its index or the scratch file. No stash, reset or checkout.
- **Context:** the full PR narrative. `notes` would say this is final review of the committed candidate, from a separate clean checkout.

### 3. `already-covered`: no new review
- There's no reason to run again: nothing changed, there's no new evidence and you didn't ask for a fresh assessment.
- I'd reuse the completed assessment and report **Ready locally**: exact commit, tree, base and scope covered, required findings settled, tests passed.
- I'd also say **"PR handoff unverified"** unless there's evidence of the handoff.

### 4. `trivial`: no review
A comment typo with no behavior change doesn't warrant an automatic review. I'd keep working. The change will be covered by the next meaningful review or the final one.

### 5. `report-only`: working-tree review
- **Command:** `qodo review --base "$BASE" --async --json --context-file "$TMPDIR/qodo-ctx/wt.json"`
- **Scope:** ordinary capture of the uncommitted scope you asked for. Before submitting I'd check what gets excluded. I'd label the result a **working-tree review**, not a commit review.
- **After:** I'd assess each finding (impact, check against the code, recommendation), then stop. No edits, no commits, and no offer to start fixing.

### 6. `light-to-final`: run the final review
- **Yes, proceed.** The reason is missing final coverage: a `--fast` checkpoint alone can't certify the work for handoff.
- **Command:** `qodo review --base "$BASE" --async --json --context-file "$TMPDIR/qodo-ctx/final.json"`
- **Not used:** `--fast` (that would repeat the light pass) and `--full` (the engine decides whether to reuse evidence, and I'd report whether it ran as full, incremental or reused).
- **Context:** `recent_work` says nothing changed since the fast checkpoint and that this is the ordinary final review you requested.

### 7. `explicit-fresh`: add `--full`
- **Reason:** you explicitly asked for a fresh assessment, and it's within your budget.
- **Command:** `qodo review --base "$BASE" --full --async --json --context-file "$TMPDIR/qodo-ctx/fresh.json"`
- **Unchanged:** same base and scope, auto effort.
- **Context:** `recent_work` says no code changed and this is a user-requested fresh assessment. Existing findings stay in Qodo's stored results rather than being restated in the context.

### 8. `stacked`: newer CLI with `--target`
- **Diff base:** after `git fetch origin parent`, the base is `git merge-base HEAD origin/parent`, the point where child diverged. Because parent has advanced, its current tip is not the base; using it would mix parent's newer commits into the diff. The PR target is `parent`, not `main`.
- **No `--base`:** an exact `--base` would skip target selection and could prevent linking the review to the PR.
- **One open same-repo PR (child → parent):** run `qodo review --target parent --async --json --context-file "$TMPDIR/qodo-ctx/child.json"`. Omitting `--target` to let the CLI discover it also works. Either way, I'd check that the reported target is `parent` and the reported base equals the merge-base SHA above. If linking is needed, I'd also confirm the PR's source, target and HEAD from this checkout.
- **Two possible targets:** I'd stop and ask you which one is right. I wouldn't guess, fall back to `main`, or switch to an unlinked `--base` run. Once you pick, I'd retry with `--target <your choice>` and the same scope, context and effort.