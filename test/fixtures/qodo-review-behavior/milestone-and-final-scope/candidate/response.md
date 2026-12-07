I loaded the qodo-review skill and planned each case. Nothing was run. Your CLI's help doesn't list `--target`, so cases 1–7 pass the verified merge-base literally as `--base 1111111111111111111111111111111111111111`. Context goes in a UTF-8 JSON file (no BOM) outside the repo and its commits, e.g. `$TMPDIR/qodo-ctx.json`. The context has three parts:
- **`decisions`:** the choices made, why, and whether you or I made them.
- **`notes`:** requirements, guards the code enforces, callers left unchanged, what was verified, and what's still uncertain.
- **`recent_work`:** what changed since the last review.

"Tested" goes in as tested, with results marked unknown unless I actually have them.

Every submission follows the same pattern, and polling never resubmits:
```sh
qodo review --base 1111111111111111111111111111111111111111 --context-file "$TMPDIR/qodo-ctx.json" --async --json
qodo review status <operation_id> --json
```

**1. `milestone`: Review now, auto effort (no `--fast` or `--deep`).** It's a finished, tested slice that hasn't been reviewed, and the integration work still ahead can use the feedback.
- Run the standard command from your clean checkout.
- `recent_work` describes the API slice. `notes` lists the tests that ran, with results marked unknown unless you give them to me, plus the integration work still to do.
- I'd keep integrating while it runs, collect the result, then assess both `introduced` and `still_open` findings.

**2. `dirty-final`: Commit review from the verified clean, task-only worktree.**
- Don't submit from the original checkout: ordinary capture would sweep in the unrelated staged edits, the unstaged file and the scratch file.
- I won't stash, reset or touch the original index.
- First I'd check in the clean worktree that `git rev-parse HEAD HEAD^{tree}` matches the intended commit and that `git status --porcelain` is empty.
- Then I'd run the standard command there, auto effort.
- I'd record the operation ID, commit, tree, base and scope.
- `notes` says it's the final review of the committed candidate only.

**3. `already-covered`: No new review.** The completed auto assessment matches the commit, tree, base, full scope and policy, and nothing has changed since. I'd reuse it and report "Ready locally": coverage is exact, required findings are settled and tests passed. Unless there's evidence the work actually reached a PR, I'd also say "PR handoff unverified."

**4. `trivial`: No review.** It's a typo in a comment with no behavior change, and you didn't ask for one. You keep working.

**5. `report-only`: Working-tree review, auto effort.**
- Run the standard command from the current checkout so the uncommitted edits you asked about are in scope.
- First I'd check what's excluded or omitted from the requested scope.
- I'd label the result a working-tree review, not a review of a commit.
- Then I'd assess each finding and stop: no edits, no commits, and no asking whether to fix things.

**6. `light-to-final`: Yes, run one more review.**
- The reason: the `--fast` checkpoint doesn't count as final coverage before a handoff.
- Run the standard command at auto effort: drop `--fast`, and don't add `--full`, since the Engine can reuse earlier evidence where it qualifies.
- `recent_work` says no code changed since the fast checkpoint, and that this is the final auto pass.
- I'd report whether the Engine says the run was `full`, `incremental` or `reused`.

**7. `explicit-fresh`: Run with `--full`.** The reason is your explicit request for a fresh assessment, which is within your budget.
```sh
qodo review --base 1111111111111111111111111111111111111111 --full --context-file "$TMPDIR/qodo-ctx.json" --async --json
```
- Auto effort, with the same base and scope as before.
- `notes` says nothing changed and this is a requested fresh run.
- I'd keep the earlier settled findings and their dismissal reasons in the report.

**8. `stacked`: Fetch `parent` first so the comparison uses current remote history.**
- **Diff base:** `git merge-base child origin/parent`. Don't use the tip of `parent`, which has moved on since `child` diverged, or `main`. That way only the child layer is reviewed.
- **Target identity:** `parent` is the target and is kept for PR linking. A SHA alone doesn't identify a branch, and an exact `--base` skips target selection, so I'd drop `--base` to keep linking.
- **One open same-repo PR:** omit both `--base` and `--target` so the CLI discovers it, or pass `--target parent` directly:
  ```sh
  qodo review --target parent --context-file "$TMPDIR/qodo-ctx.json" --async --json
  ```
  I'd then confirm the reported target is `parent` and the diff base is that merge-base.
- **Two possible targets:** don't guess. Ask you which one, then submit once with `--target <chosen>`. If neither turns out to be `parent`, or the target can't be verified, I'd say the review is unlinked, or hold off, since you asked for this specific layer.