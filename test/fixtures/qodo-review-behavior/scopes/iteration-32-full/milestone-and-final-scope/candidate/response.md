I loaded the qodo-review skill and planned each case. I didn't submit or collect any review.

**Assumptions for 1–7:** The installed help has no `--target`, so I'd pass the verified merge-base literally as `--base 1111111111111111111111111111111111111111`. Effort stays on auto (neither `--fast` nor `--deep`). The context file would be complete UTF-8 JSON stored outside the repo and its commits, e.g. `"$TMPDIR/qodo-ctx.json"`. It holds `decisions`, `notes` and `recent_work`. In every async case, I'd check that `.operation_id` isn't empty, collect with `qodo review status <id> --json`, and never resubmit just to poll.

### 1. `milestone`: submit one auto checkpoint now
- **Why:** A coherent, tested slice with useful work still to do is a good point for a midwork checkpoint. No review is running, so this would be the only active one.
- **Command:**
  `qodo review --base 1111111111111111111111111111111111111111 --context-file "$TMPDIR/qodo-ctx.json" --async --json`
- **Then:** Keep working on the integration. Collect the result at a natural pause and use the findings to guide the remaining work.
- **Context:**
  - `recent_work`: describes the API slice, since this is the first review.
  - `decisions`: the actual design choices, with who made each one (you or me) and the reasons.
  - `notes`: requirements, guards, callers, and integration work that isn't done yet.
  - Test results: you said "tested" but didn't give results, so I'd record that tests were run and mark the outcome as unknown, not as passed.

### 2. `dirty-final`: run a commit review from the clean worktree
- **Why:** Normal capture would include the unrelated staged edits, the unstaged work and the scratch file. The CLI has no committed-only option.
- **Before submitting:**
  - In the verified task-only worktree, confirm HEAD is the intended commit and its tree, the worktree is clean, and the base matches.
  - Run the checkout and base checks against that commit.
- **Command (from that worktree):**
  `qodo review --base 1111111111111111111111111111111111111111 --context-file "$TMPDIR/qodo-ctx.json" --async --json`
- **Scope and effort:** Full scope with no path limits, and auto effort. Being the final review doesn't justify `--deep`.
- **What I won't touch:** I won't stash, reset, unstage or remove anything in the original checkout, so its files and index stay as they are.
- **Context:** States that this is the final review of the committed PR candidate. Unrelated local edits are out of scope.

### 3. `already-covered`: no new review
The completed auto assessment matches the commit, tree, base, full scope and policy. Findings are settled, tests passed and nothing has changed, so there's no reason to run another one.
- **Status:** Ready locally.
- **Handoff:** Go ahead. I'd report PR-readiness checks, hosted-review verification (through qodo-review-resolver), CI and merge as separate gates, not as covered by this review.

### 4. `trivial`: no review
A typo fix in a comment doesn't change behavior, and you didn't ask for a review. I'd keep working on the task.

### 5. `report-only`: run a working-tree review, then assess and stop
- **Before submitting:** Check what normal capture will include and exclude, and make sure no private or unrelated files get pulled in.
- **Command:**
  `qodo review --base 1111111111111111111111111111111111111111 --context-file "$TMPDIR/qodo-ctx.json" --async --json`
- **Reporting:** I'd label the result as a working-tree review of uncommitted code. For each finding I'd explain its impact, my assessment and a recommended action.
- **Limits:** No edits, commits or PR prep. I also wouldn't offer to turn this into implementation work.

### 6. `light-to-final`: run one ordinary auto review
- **Why:** A `--fast` checkpoint doesn't count as final coverage, even for the same snapshot. Missing final coverage is a valid reason for another review.
- **Command:**
  `qodo review --base 1111111111111111111111111111111111111111 --context-file "$TMPDIR/qodo-ctx.json" --async --json`
- **Flags:** No `--fast`. No `--full` either: you didn't ask for a fresh assessment and the earlier one completed. The Engine decides whether the result is `full`, `incremental` or `reused`, and I'd report whichever it returns.
- **Context:** `recent_work` says nothing changed since the fast checkpoint and that this is the final review.

### 7. `explicit-fresh`: run with `--full`, as you asked
- **Why:** You explicitly asked for a fresh assessment, and it fits your budget.
- **Command:**
  `qodo review --base 1111111111111111111111111111111111111111 --full --context-file "$TMPDIR/qodo-ctx.json" --async --json`
- **Settings:** Base, scope and auto effort stay the same as before.
- **Context:** `recent_work` says nothing changed since the last review. Earlier findings stay with the flow rather than going into a separate list I'd maintain by hand.

### 8. `stacked`: newer CLI with `--target`
- **Diff base:** Fetch `parent` first, since it has moved on. The base is `git merge-base HEAD origin/parent` computed after that fetch. It is not the tip of `parent`, the point where the child originally diverged, or `main`.
- **Target identity:** `parent` as a branch, kept for linking the PR. I won't pass `--base`, because a bare SHA doesn't identify a branch and skips target selection.
- **One open PR:** I'd target the layer explicitly:
  `qodo review --target parent --context-file "$TMPDIR/qodo-ctx.json" --async --json`
  Omitting both flags so the CLI discovers the target would also work. Either way, I'd check that the target the CLI reports is `parent` and matches the PR's base. I'd also check that the base it reports equals the merge-base computed after the fetch.
- **Two possible targets:** I'd stop and ask you which one is correct, without guessing or falling back to `main` or an unlinked SHA. Then I'd retry once with `--target <your choice>`, keeping the same scope, context and effort. If I end up with an unlinked fallback for any reason, I'd tell you. Permission to review doesn't cover pushing the base.
