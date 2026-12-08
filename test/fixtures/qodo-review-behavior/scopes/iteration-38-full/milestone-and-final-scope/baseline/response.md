Nothing below was run. These are the planned steps and the reasons for each, based on your synthetic facts. Wherever I write `qodo`, I mean the installed CLI you already checked; version and identity checks are reused, not repeated. Every context file is UTF-8 JSON stored outside the repo, so it never ends up in the reviewed diff or a commit. `BASE=1111111111111111111111111111111111111111` is the merge-base you verified; I pass it as a literal value, never the target branch's tip.

### 1. `milestone`: review now, in the background
A finished, tested slice whose feedback can shape the remaining integration work is a good time to review.
```sh
qodo review --base 1111111111111111111111111111111111111111 --async --json --context-file "$TMPDIR/qodo-ctx-milestone.json"
```
- **Effort:** auto (no `--fast` or `--deep`), because you didn't ask for either. **Scope:** full ordinary capture; the worktree is clean after the task commit.
- **Context:**
  - `decisions`: the API choices, each marked as yours or mine, with the reason where it's known.
  - `notes`: requirements, callers, existing guards. It says "tested" only as you stated it; it won't claim "tests passed" unless I have the results.
  - `recent_work`: "First review: implemented the API slice."
- **While it runs:** I save the operation ID with the base, commit and scope, and keep working on integration. At a natural pause I run `qodo review status <operation-id>`. I won't submit again to check progress.

### 2. `dirty-final`: review from the clean worktree
Help has no committed-only option, and ordinary capture in your main worktree would pick up the unrelated staged and unstaged edits and the scratch file. So I'd run the review from the verified task-only clean worktree, after confirming its HEAD is the intended commit:
```sh
cd <clean-task-worktree>
git rev-parse HEAD
git merge-base HEAD origin/main   # expect 1111…
qodo review --base 1111111111111111111111111111111111111111 --async --json --context-file "$TMPDIR/qodo-ctx-final.json"
```
- I don't stash, reset or commit anything in the original worktree, and I leave its index alone.
- **Effort:** auto, with every intended path included.
- **Context:** `notes` says this is a final review of the committed PR candidate, collected from a clean worktree at that commit.
- **After it completes:** I check that the reported commit/tree and any exclusions match the candidate.

### 3. `already-covered`: no new review
The intended commit, base, scope and policy already have a complete auto assessment, findings are settled and tests passed. Nothing changed, so another review would just repeat it. I'd report **Ready locally** and hand over. Creating the PR, publishing notes, hosted Qodo status and CI are separate steps, and none of them is done yet.

### 4. `trivial`: no review
A comment typo with no behavior change isn't worth a review, and you didn't ask for one. I'd keep working. The change still gets covered later, in the final review of the whole change before handoff.

### 5. `report-only`: review the uncommitted work, no edits
```sh
qodo review --base 1111111111111111111111111111111111111111 --json --context-file "$TMPDIR/qodo-ctx-report.json"
```
- **Scope:** ordinary working capture of what you asked for. No commits.
- **Effort:** auto. I run it in the foreground because I have nothing else to do while it runs; `--async` plus `status` would also work.
- **Context:** `notes` says this is a review-only request of uncommitted work, plus what you've told me about intent and tests.
- **Result:** I assess every finding (introduced and still open, with resolved and dismissed listed separately), report coverage, and stop. I won't edit or offer to start fixing.
- **Limitation I'd mention:** this reviews the working tree, not a committed PR candidate.

### 6. `light-to-final`: run one ordinary review
A `--fast` checkpoint isn't ordinary final coverage, and that gap is the specific reason for one more review.
```sh
qodo review --base 1111111111111111111111111111111111111111 --async --json --context-file "$TMPDIR/qodo-ctx-final.json"
```
- **Same as the checkpoint:** base and full scope stay the same. I only drop `--fast`, which makes it auto.
- **No `--full`:** you didn't ask for a fresh assessment, and the checkpoint was complete. The Engine decides whether the result is `full`, `incremental` or `reused`, and I report what it says.
- **Context:** `recent_work` says no code changed since the fast checkpoint; this is the ordinary final review before handoff. Findings already stored from the checkpoint are carried forward, not rewritten as a manual list.

### 7. `explicit-fresh`: run with `--full` because you asked
```sh
qodo review --base 1111111111111111111111111111111111111111 --full --async --json --context-file "$TMPDIR/qodo-ctx-fresh.json"
```
- **Reason:** you explicitly requested a fresh assessment, and it fits your budget. Without that request I'd reuse the existing coverage.
- **Effort and scope:** auto, with the same base and scope. I count this run against your budget.
- **Context:** `recent_work` says no changes since the last assessment; fresh assessment requested by the user. Earlier settled findings are listed separately from anything new.

### 8. `stacked`: review only the child layer
- **Diff base:** the merge-base of the child with the freshly fetched parent:
  ```sh
  git fetch origin parent
  CHILD_BASE=$(git merge-base HEAD origin/parent) || { echo "Cannot resolve merge-base with origin/parent" >&2; exit 1; }
  ```
  Parent has moved ahead since the child branched, so I use the merge-base, not `origin/parent`'s tip. Using the tip would mix the parent's newer commits into the child's diff. I don't use `origin/main` either, because that would include the parent's layer. If the merge-base can't be resolved, I stop rather than fall back to a tip.
- **If the child has one open same-repo PR:** I confirm that PR's base branch is `parent`, and that the installed help really has `--target`. Then:
  ```sh
  qodo review --base "$CHILD_BASE" --target <the child's PR, from the CLI's reported identity> --async --json --context-file "$TMPDIR/qodo-ctx-child.json"
  ```
  `notes` describes the stack and says only the child layer is in scope.
- **If the CLI reports two possible targets:** I don't guess. I show you both, with branch, PR and base for each, and ask which one is the child layer. I only submit after you choose, keeping the same base and context. Defaulting to `main`, or to the parent's tip, would review the wrong change.