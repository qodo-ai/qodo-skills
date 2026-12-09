I loaded the qodo-review skill and planned each case from your facts. Nothing ran and nothing was submitted. In every command, `qodo` stands for the installed invocation that already passed the version and identity checks. `BASE` is the merge-base SHA you gave me. I write it out literally so no placeholder is left unresolved:

```sh
BASE=1111111111111111111111111111111111111111
```

I keep the context file outside the diff and out of commits, for example `$TMPDIR/qodo-ctx-<task>.json` or a `.qodo/` path that is git-ignored. Every submission keeps the base, scope, operation ID and context in task state.

---

### 1. `milestone`: review now, then keep working
This is a tested, coherent slice and the feedback can still guide the integration work, so it's a good point for a checkpoint. I'd use auto effort (no `--fast` or `--deep`) and run it async so I can keep working.

```sh
qodo review --base "$BASE" --context-file "$CTX" --async --json
qodo review status <operation_id> --json   # at natural pauses; exit 2 → respect retry_after
```
Context:
- **decisions:** the API design choices, each marked as yours or mine, with reasons where known.
- **notes:** requirements, callers, guards with file and function citations, the exact tests run and their results, and the integration work still to come (not built yet).
- **recent_work:** "First review: implemented API slice X."

While it runs I'd continue the integration work and avoid a second submission. When the result is in, I'd check its findings against the code as it stands then, since the code will have moved on.

### 2. `dirty-final`: review from the clean task-only worktree
The CLI has no committed-only option, and an ordinary capture here would pull in the unrelated staged edits, the unstaged work and the scratch file. So I'd run from the verified clean worktree and leave the original checkout and its index alone: no stash, reset or commit there.
```sh
cd /path/to/clean-worktree          # verified at intended commit
git status --porcelain               # confirm empty
git merge-base HEAD origin/main      # confirm == 1111…; else stop
qodo review --base "$BASE" --context-file "$CTX_OUTSIDE_WORKTREE" --async --json
```
- Effort is auto, since this is a final review and nothing calls for more.
- The context covers the full PR candidate. It says the review comes from an isolated worktree at commit `<sha>`, and that the unrelated edits in the original checkout were left out on purpose.
- I'd check the reported exclusions and confirm every intended path was covered.

### 3. `already-covered`: no new review
The completed auto assessment matches this exact commit, base, scope and policy. All required findings are settled and tests passed. With no new code or evidence, another run would just buy the same review again. I'd report **Ready locally**, citing the existing operation. I'd also say that PR, hosted-review, CI and merge checks are separate steps.

### 4. `trivial`: no review
A typo fix in a comment doesn't change behaviour, and you didn't ask for a review. I'd keep working. The change will be covered by the next useful checkpoint or the final review.

### 5. `report-only`: review the working changes, then stop
An ordinary capture is exactly right here: it includes the uncommitted changes and eligible untracked files. I'd make no commits.
```sh
qodo review --base "$BASE" --context-file "$CTX" --async --json
```
I'd assess each finding (impact, my judgment against the code, recommended action) and then stop. I wouldn't edit, offer to fix, or store dismissals. I'd note that this covers the local working state, not any future PR.

### 6. `light-to-final`: proceed with one ordinary auto review
A `--fast` checkpoint alone doesn't count as final coverage, so that gap is the reason to submit. Effort goes back to auto. I'd keep the same base and full intended scope, with no path limits, and I wouldn't add `--full`. The Engine decides whether it can reuse evidence and reports `full`, `incremental` or `reused`.
```sh
qodo review --base "$BASE" --context-file "$CTX" --async --json
```
`recent_work` would say: "No code changes since the fast checkpoint; requesting final review before handoff." I'd carry over any open findings from the fast run and report the actual reuse mode.

### 7. `explicit-fresh`: run with `--full`
The only reason is your explicit request, and it fits your budget. Effort stays auto.
```sh
qodo review --base "$BASE" --context-file "$CTX" --full --async --json
```
`recent_work` would say "No code changes; user requested a fresh full assessment." The earlier settled findings stay as they are. I'd report new findings separately from existing ones.

### 8. `stacked`: review only the child layer
- **Help first:** I'd read `qodo review --help` on the newer CLI to see what `--target` actually means. The skill's references don't document it, so I wouldn't guess.
- **Diff base:** I'd fetch the parent and use the child's merge-base with it, never main's merge-base or the parent's current tip:
  ```sh
  git fetch origin parent
  CHILD_BASE=$(git merge-base HEAD origin/parent) || exit 1
  ```
  Because the parent has moved on, that merge-base is older than the parent's tip. That's correct: it isolates the child's own commits. Using the tip would mix the parent's new commits into the diff, inverted. If no merge-base exists, I'd stop.
- **One open same-repo PR:** its target branch should be `parent`. I'd check that against the fetched ref, then submit:
  ```sh
  qodo review --base "$CHILD_BASE" --target <that PR / parent identity, per help> --context-file "$CTX" --async --json
  ```
  The context would explain the stack (`child → parent → main`) and that the parent has advanced.
- **CLI reports two possible targets:** I wouldn't pick one or fall back to `main`. I'd show you both candidates with their branches and PRs and ask which is intended. Until then the review is **blocked**, not run against a guessed target. Once you choose, I'd recompute the merge-base against that target and submit with the same scope, context and effort.