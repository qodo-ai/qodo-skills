I loaded the qodo-review skill and planned against it. Nothing below has been run. Every command uses the CLI invocation you already resolved and checked. In scenarios 1–7 the CLI has no `--target`, so I pass the verified merge base `1111111111111111111111111111111111111111` literally as `--base` every time. Effort stays on auto (neither `--fast` nor `--deep`) unless I say otherwise. Context files are UTF-8 with no BOM and live outside the repo, so they never become part of the reviewed diff.

---

### 1. `milestone`: submit a midwork checkpoint now

**Why:** This is a coherent, tested slice that hasn't been reviewed, and there's still integration work the feedback can guide. That makes it a useful checkpoint. No review is active.

**Before submitting:**
- Check that the task commit holds only task edits.
- Look at the full patch from `1111…` to HEAD.
- Confirm the worktree is clean.

**Command:**
```sh
qodo review --base 1111111111111111111111111111111111111111 --async --json \
  --context-file "$TMPDIR/qodo-ctx-milestone.json"
```

**Context to send:**
- `decisions`: the actual API design choices, who made each one (you or me), and the reason if known.
- `notes`: the expected API behavior and the guards and callers it relies on (with file references), the checks run and their actual results, and what remains (the integration work isn't done yet).
  - You said "tested," not "tests passed." Unless I have the real results, I'll record the outcome as unknown.
- `recent_work`: "First review: implemented API slice X."

**Then:** Save the JSON response, take the `.operation_id`, and keep working on integration. Every so often I'd poll `qodo review status <operation-id>`:
- Exit 2 means it's still running; I'd wait the returned `retry_after`.
- Exit 0 means it's done: I'd check the operation and snapshot identities, then assess both `introduced` and `still_open`.
- Exit 1 means it failed or expired. I'd never treat that as a clean result.

### 2. `dirty-final`: review the committed candidate from the clean worktree

**Why not the main checkout:** Ordinary capture would pick up the unrelated staged edits, the unstaged work and the scratch file. The CLI has no committed-only option. I won't stash, reset or unstage anything in your original checkout. Your files and index stay exactly as they are.

**Before submitting:**
- In the verified task-only worktree, confirm that `git rev-parse HEAD` equals the intended commit and `git status --porcelain` is empty.
- Look at the full patch from `1111…` to HEAD.

**Command:**
```sh
cd /path/to/clean-task-worktree
qodo review --base 1111111111111111111111111111111111111111 --async --json \
  --context-file "$TMPDIR/qodo-ctx-final.json"
```

**Context to send:**
- The task's decisions and notes.
- In `notes`: say this is the final pre-PR review of commit `<sha>`, and that the unrelated edits in your main checkout are deliberately out of scope.
- `recent_work`: describes the whole candidate.

**Before handoff:** Completed coverage has to match the commit *and* its tree, the base and the full path scope.

### 3. `already-covered`: no new review

There's no concrete reason to review again: nothing changed and there's no new evidence. I'd reuse the completed auto assessment and report **Ready locally**:
- coverage is exact,
- all required findings are settled,
- tests passed.

Unless there's evidence the work was actually handed off to a PR, I'd also say "PR handoff unverified."

### 4. `trivial`: no review

A typo fix in a comment with no behavior change doesn't warrant an automatic review. I'd keep going with the task. It will be covered by a later milestone or final review.

### 5. `report-only`: working-tree review, then stop

**Before submitting:** Check that ordinary capture matches the uncommitted scope you asked for and that nothing unwanted is included. You said it's safe to collect. I won't commit anything.

**Command:**
```sh
qodo review --base 1111111111111111111111111111111111111111 --async --json \
  --context-file "$TMPDIR/qodo-ctx-report.json"
```

**Context to send:**
- `notes`: say this is a review of your uncommitted changes with no edits allowed, plus your stated requirements and the checks run with their actual results.
- `recent_work`: describes the uncommitted changes.

**After:** I'd label the result a working-tree review, not a review of the pushed tree. I'd assess each finding (impact → assessment against the code → recommendation) and stop there. No edits, and I wouldn't offer to turn this into implementation work.

### 6. `light-to-final`: yes, run a final auto review

**Reason:** An unchanged `--fast` checkpoint doesn't count as the required final coverage.

**Command:** Same base and scope, with no `--fast` and no `--full`. The Engine decides whether the result is `full`, `incremental` or `reused`.
```sh
qodo review --base 1111111111111111111111111111111111111111 --async --json \
  --context-file "$TMPDIR/qodo-ctx-final.json"
```

**Context to send:**
- `recent_work`: "No code or evidence changed since the fast checkpoint; this is the ordinary final assessment before handoff."
- Decisions and notes refreshed from the actual code.

**After:** I'd report the coverage mode the Engine returns. Findings still open from the fast pass stay in the earlier backlog; they aren't reported as new.

### 7. `explicit-fresh`: run it with `--full`

**Reason:** You explicitly asked for a fresh assessment, and it's within your budget. Effort stays auto.

**Command:**
```sh
qodo review --base 1111111111111111111111111111111111111111 --full --async --json \
  --context-file "$TMPDIR/qodo-ctx-fresh.json"
```

**Context to send:**
- `recent_work`: "No changes since the prior complete assessment; fresh full assessment requested by the user."
- The prior stored findings and dismissal reasons stay with the review flow. I wouldn't rebuild them by hand.

### 8. `stacked`: on the newer CLI, use `--target`

**Diff base:** This should be the merge base of the child with the parent, not the parent's tip. The parent has moved on, so diffing against its tip would mix the parent's newer commits into the child's layer. Steps:
1. Run `git fetch origin parent`.
2. Let `--target` work out the merge base.
3. Don't also pass `--base`: a SHA doesn't identify a branch, and it could stop the review from linking to the PR.

**Target identity:** `parent` is kept as the comparison branch, and the PR is linked through it.

**Case A: one open same-repo PR from `child`.** Check that the PR's head is `child`, its base is `parent`, and its HEAD matches. Then:
```sh
qodo review --target parent --async --json --context-file "$TMPDIR/qodo-ctx-child.json"
```
Running with neither flag would also discover the unique PR. I'd still pass `--target parent` explicitly because you asked for a specific stack layer. Afterwards I'd confirm the reported target is `parent`.

**Case B: the CLI reports two possible targets.** I'd stop before retrying. I'd show you both candidates and ask which one is the child layer's parent. I wouldn't pick one myself or fall back to a tip SHA. Once you choose, I'd retry with `--target <your choice>`, keeping the same scope, context and effort.

**Context to send:**
- `notes`: say this reviews only the child layer of `child → parent → main`, and that the parent's newer commits are out of scope.