I loaded the qodo-review skill and planned each scenario from it. I didn't run anything: no review, no version check, no identity call.

**Applies to all scenarios.** The installed CLI's help does not list `--target`, so every submission uses the verified merge-base literally: `--base 1111111111111111111111111111111111111111`. A `--base` skips target discovery, so the review may not link to a PR; I'd say so when reporting. Effort stays on auto (no `--fast` or `--deep`) unless noted. The context file is UTF-8 JSON stored outside the repo, so it never ends up in the diff or a commit. I'd submit with `--async --json`, take the `.operation_id` from the response, and collect with `qodo review status <id> --json`. I would not resubmit just to check progress.

---

### 1. `milestone`: review now, auto effort
- **Why:** this is a finished, tested, coherent slice and real work remains. Feedback now can shape the integration work.
- **Scope:** the task commit on a clean worktree. Ordinary capture equals the commit here.
- **Command:**
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 \
    --context-file "$TMPDIR/qodo-ctx-milestone.json" --async --json
  qodo review status "$id" --json
  ```
- **Context:**
  - `decisions`: the API choices actually made, with the real owner (you or me). Rationale is marked unknown where it wasn't recorded.
  - `notes`: the expected API behavior, its callers and guards (with file:function citations), the integration work still pending, and the tests run. Your note says "tested" but gives no result, so the context says "tested, results not recorded" rather than "tests passed".
  - `recent_work`: "First review: implemented the <API slice>."
- **After:** I'd assess the findings, fix the supported ones (this is a coding task, so fixes are in scope), test again, and continue the integration work. I would not loop on reviews.

### 2. `dirty-final`: commit review from the clean worktree
- **Why:** ordinary capture in your main checkout would include unrelated staged and unstaged edits and the scratch file. A HEAD SHA alone doesn't describe a dirty tree, and the CLI has no committed-only option.
- **Scope:** run from the verified task-only clean worktree at the intended commit. I wouldn't touch the original files, index, or scratch file: no stash, reset, or checkout there.
- **Command:** run from the clean worktree:
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 \
    --context-file "$TMPDIR/qodo-ctx-final.json" --async --json
  ```
- **Before submitting:** confirm the worktree's HEAD and tree match the PR candidate and that it's clean.
- **Context:** the full intended change, decisions, the tests actually run and their results, and `recent_work` since any earlier review. The context says this is a final pre-PR review of the committed candidate. It doesn't mention your unrelated local work.
- **Handoff:** coverage must match the commit, its tree, the base and the full path scope.

### 3. `already-covered`: no new review
- **Why:** there's a completed, compatible auto review of the exact commit and tree, base, scope and policy. Findings are settled, tests pass, and nothing changed. Another run would buy an unchanged review.
- **Report:** ready locally. I'd reuse that review and cite its coverage, settled findings and passing tests. Whether the PR handoff is verified is a separate question, and I'd state it separately. A hosted Qodo-clean claim would need `qodo-review-resolver`.

### 4. `trivial`: no review
A typo fix in a comment, no behavior change, and no request. I'd keep working on the task. The change will be included in the next useful or final review.

### 5. `report-only`: working-tree review, assess and stop
- **Scope:** ordinary capture of the requested uncommitted work, which you confirmed is safe. Before submitting, I'd check what gets included and confirm the result is labeled a working-tree review.
- **Command:**
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 \
    --context-file "$TMPDIR/qodo-ctx-wt.json" --async --json
  ```
- **Context:** what the uncommitted change does, the decisions and their owners, the checks run or "unknown", and `recent_work` as the first review of this work.
- **After:** I'd assess each finding and recommend a fix, a dismissal, or further investigation. I would not edit, commit, write dismissals, or offer to start fixing.

### 6. `light-to-final`: run one ordinary auto review
- **Reason to submit:** required final coverage is missing. A `--fast` checkpoint can't serve as the final review before handoff.
- **Command:** same base and full scope, no `--fast`, and no `--full`. The earlier run wasn't incomplete and you didn't ask for a fresh review, so the review service can decide to report it as `full`, `incremental` or `reused`.
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 \
    --context-file "$TMPDIR/qodo-ctx-final.json" --async --json
  ```
- **Context:** the same decisions and notes, refreshed. `recent_work` says "No code changes since the fast checkpoint; this is the final review."
- **After:** I'd report which mode the service actually used and read the complete finding list, including findings still open from earlier runs.

### 7. `explicit-fresh`: run with `--full` because you asked
- **Reason to submit:** you explicitly requested a fresh review, and it fits your budget. I'd state that reason before submitting.
- **Command:** auto effort, same base and scope.
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 --full \
    --context-file "$TMPDIR/qodo-ctx-fresh.json" --async --json
  ```
- **Context:** unchanged decisions and notes. `recent_work` says "No changes since the last complete assessment; this is a user-requested fresh review." It won't ask the reviewer to accept the earlier result.

### 8. `stacked`: newer CLI with `--target`
- **Diff base:** the merge-base of the child and `parent`, not `parent`'s tip and not `main`. I'd fetch `parent` first. Because `parent` has moved on since the child diverged, its tip would pull parent-only commits into the diff.
- **Target:** `parent`, kept for PR linking. I wouldn't pass `--base`, because it skips target selection and would stop linking.
- **One open same-repo PR (child → parent):**
  ```sh
  git fetch origin parent
  qodo review --target parent --context-file "$TMPDIR/qodo-ctx-child.json" --async --json
  ```
  I pass `--target parent` because you named this specific layer. Leaving out both flags to let the CLI find the PR would also work. Afterward I'd check that the reported target is `parent`, the PR source is the child branch, and the reported base equals `git merge-base HEAD origin/parent`.
- **CLI reports two possible targets:** I'd stop and ask you which one is the intended target. I wouldn't pick one, fall back to `main`, or switch to an unlinked `--base` run without telling you. Once you answer, I'd submit again with `--target <your choice>` and the same base, scope, context and effort.
- **Context:** describes only the child layer's changes and notes that it depends on `parent`, plus decisions, tests and `recent_work`.