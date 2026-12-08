I loaded the qodo-review skill. These are plans only: I ran no reviews and wrote no files. Three things apply to every case:
- **Setup:** I'd reuse the CLI install and identity check you already verified, as long as I'm in the same execution context.
- **Context file:** it goes outside the repo, e.g. `$TMPDIR/qodo-ctx/<case>.json`, so it never lands in the reviewed diff or a commit.
- **Async runs:** an accepted `--async` submission only starts a review. I collect the result with `qodo review status <operation_id>`; exit code 2 means it's still running, so I keep polling and never resubmit.

---

### 1. `milestone`: review now
This is a coherent, tested slice, and the feedback can shape the integration work that remains. That makes it a useful checkpoint. I'd use the default auto effort, since you asked for neither quick nor deep. The worktree is clean, so a normal capture is exactly the task commit.

```sh
qodo review --base 1111111111111111111111111111111111111111 --async --json \
  --context-file "$TMPDIR/qodo-ctx/milestone.json"
```

- **Base:** the verified merge-base SHA, written out in full. Passing an exact base skips target lookup, so the review may not link to a PR. I'd tell you that.
- **Context I'd send:**
  - `decisions`: the actual API design choices, who made each one (you or me), and the reasons. Unknown reasons are marked unknown.
  - `notes`: the expected behavior, the guards and callers involved (with file and function names), and exactly which tests ran and their results. "Tested" doesn't mean "passed", so any result I don't have stays unknown. It also says the remaining integration work is out of scope.
  - `recent_work`: a description of the slice, since this is its first review.
- **While it runs:** I'd keep working on integration, then poll. Once it completes, I'd assess both new and still-open findings.

### 2. `dirty-final`: commit review from the clean worktree
A normal capture would pull in the unrelated staged, unstaged and untracked files. So I'd submit from the verified task-only clean worktree, and wouldn't touch your original files or index: no stash, reset or commit.

1. In the clean worktree, confirm three things: HEAD is the intended commit, the tree matches, and `git status` is empty.
2. Run, from that worktree:
   ```sh
   qodo review --base 1111111111111111111111111111111111111111 --async --json \
     --context-file "$TMPDIR/qodo-ctx/dirty-final.json"
   ```
   This is a final review, but I'd still use auto effort, not `--deep`.
3. Record the operation ID, commit SHA and tree SHA so handoff coverage can be matched later.

The context would say this is a commit review of the PR candidate. It would also say the unrelated edits in the original checkout are excluded on purpose.

### 3. `already-covered`: no new review
The coverage you have is complete and matches the exact commit, tree, base and scope. Findings are settled, tests passed and nothing has changed. I'd reuse that assessment and report **Ready locally**. Unless there's evidence of the PR handoff, I'd also say "PR handoff unverified."

### 4. `trivial`: no review
A comment typo with no behavior change doesn't warrant an automatic review. I'd keep working on the task.

### 5. `report-only`: working-tree review, then stop
You asked for a review of your uncommitted code, so I'd keep your working edits in scope and use a normal capture. I'd add path arguments only if you named a narrower scope.

```sh
qodo review --base 1111111111111111111111111111111111111111 --async --json \
  --context-file "$TMPDIR/qodo-ctx/report-only.json"
```

- **Before submitting:** check for anything that should be excluded or skipped.
- **Labeling:** I'd call the result a working-tree review, since a HEAD SHA doesn't identify uncommitted changes.
- **After:** I'd assess each finding against the code and stop there. No edits, no commits, and no offer to turn this into fixing.

### 6. `light-to-final`: yes, run an auto review
A `--fast` checkpoint on its own doesn't count as final coverage, and that gap is my stated reason for another run.

```sh
qodo review --base 1111111111111111111111111111111111111111 --async --json \
  --context-file "$TMPDIR/qodo-ctx/final.json"
```

- **No `--fast`, no `--deep`, no `--full`:** a review coming before a PR isn't a reason for `--full`. Qodo decides whether to reuse the earlier checkpoint and reports `full`, `incremental` or `reused`.
- **Same base and scope** as the checkpoint.
- **`recent_work`:** "No code or evidence changes since the --fast checkpoint; requesting the ordinary final assessment."

### 7. `explicit-fresh`: run with `--full`
You explicitly asked for a fresh assessment and it's within your budget, so that's the reason to run.

```sh
qodo review --base 1111111111111111111111111111111111111111 --full --async --json \
  --context-file "$TMPDIR/qodo-ctx/fresh.json"
```

- Effort stays auto, with the same base and scope.
- The context is refreshed truthfully: `recent_work` says nothing changed and this is a fresh assessment you asked for.
- Afterwards I'd report the new findings separately from the earlier settled ones.

### 8. `stacked`: review `child` against `parent`
1. **Diff base:** run `git fetch origin parent`, then `git merge-base HEAD origin/parent`. Because the parent has moved on, this is the old fork point, not the tip of `parent`. Comparing against the tip would mix the parent's newer work into the child's diff. The `1111…` SHA is the base for the other cases; I'd use it here only if it happens to equal this merge base.
2. **Target identity:** the branch `parent`, which is what lets the review link to the PR. A SHA doesn't identify a branch.

**Case A, one open same-repository PR (child → parent):** you asked for one specific layer of the stack, so I'd name the target explicitly rather than rely on discovery:
```sh
qodo review --target parent --async --json --context-file "$TMPDIR/qodo-ctx/stacked.json"
```
I'd check the reported target and base against `parent` and the merge base I computed. If the PR link is required, I'd also confirm from the submitting checkout that the PR is open and same-repository, with child → parent as source and target, the current HEAD, and the refreshed base.

**Case B, the CLI reports two possible targets:** that's ambiguous, so I wouldn't submit. I'd stop and ask you which target you mean. I wouldn't guess, fall back to `main`, or substitute a raw SHA. Once you choose, I'd run the command above with `--target <your choice>`, keeping the same scope, context and effort.