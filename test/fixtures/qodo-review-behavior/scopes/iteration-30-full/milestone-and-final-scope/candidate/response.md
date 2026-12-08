I loaded qodo-review and worked through all eight cases. I ran nothing: no review, no git commands. Below, `qodo` means the installed CLI path you already resolved and checked. Your CLI has no `--target` flag, so every submission passes the exact merge-base: `--base 1111111111111111111111111111111111111111`.

**Context file used in every submission:** I'd write it fresh each time to `$TMPDIR/qodo-ctx-<task>.json`, outside the repo so it never ends up in the diff or a commit. It has three fields:
- `decisions`: the real choices made, with their reasons, and whether you or I made each one.
- `notes`: requirements, guards the code enforces, callers that didn't change, and which checks ran with their actual results. "Tested" with no result recorded is written as "result unknown," not "tests passed." Unanswered questions go here too.
- `recent_work`: what changed since the last review of this branch.

It never contains secrets.

---

### 1. `milestone` → review now, ordinary depth, in the background
This is worth reviewing now: it's a finished, tested slice, and the feedback can shape the integration work still ahead. The worktree is clean, so I'd submit from your current checkout. I'd use the default depth (no `--fast` or `--deep`) since you asked for neither.
```sh
CTX="$TMPDIR/qodo-ctx-milestone.json"   # recent_work: "First review: API implementation slice — <endpoints/handlers>"
submission="$(qodo review --base 1111111111111111111111111111111111111111 --context-file "$CTX" --async --json)" || { printf '%s\n' "$submission" >&2; exit 1; }
id="$(printf '%s\n' "$submission" | jq -er '.operation_id | select(type=="string" and length>0)')"
```
Then I'd keep working on integration. At a natural pause I'd run `qodo review status "$id" --json`: exit 2 means wait as long as `retry_after` says, then check the same ID again. Only one background review runs at a time, and I never resubmit just to check progress. When it finishes, I'd read the coverage info and the full list of findings (new and still-open), and confirm the result matches the commit and base I submitted.

### 2. `dirty-final` → run it from the clean task-only worktree
A normal run from your main checkout would also pick up the unrelated staged edits, the other file's unstaged work and your private scratch file. There's no option to review commits only. So I'd `cd` into the clean worktree you already verified, recheck that HEAD is the intended commit and `git status` is clean, then submit:
```sh
qodo review --base 1111111111111111111111111111111111111111 --context-file "$TMPDIR/qodo-ctx-final.json" --async --json
```
I'd collect it with `review status` as in case 1. It uses default depth (being a final review isn't a reason for `--deep`). Your original working files and index stay untouched: no stash, reset, clean or commit. The result counts as final coverage only if the commit and tree, base and full scope match what you're handing over.

### 3. `already-covered` → no new review
A complete default-depth assessment already covers this exact commit, tree, base, scope and policy. Nothing has changed and the required findings are settled, so another run has no purpose. I'd send no command and report it as **ready locally**: completed coverage, settled findings, tests passing. Opening a PR, CI and merge are separate steps after that.

### 4. `trivial` → no review
Fixing a typo in a comment doesn't justify an automatic review. I'd keep going with the task and let the next real slice or the final review cover it.

### 5. `report-only` → review the uncommitted working tree, report only
I'd keep the scope you asked for: staged, unstaged and eligible untracked files. Before submitting, I'd check the list of collected files for anything that shouldn't go out. Then:
```sh
qodo review --base 1111111111111111111111111111111111111111 --context-file "$TMPDIR/qodo-ctx-report.json" --async --json
```
I'd collect it with `review status`. The report would say clearly that this reviewed uncommitted work, so it doesn't certify any pushed commit. For each finding I'd explain the impact, check it against the code, and recommend fix, dismiss or investigate. Then I'd stop: no edits, no commits, and no offer to start implementing.

### 6. `light-to-final` → yes, one more run at default depth
A quick `--fast` checkpoint doesn't count as final coverage. The reason for another run is that this final coverage is missing, not that code changed. So:
```sh
qodo review --base 1111111111111111111111111111111111111111 --context-file "$TMPDIR/qodo-ctx-final.json" --async --json
```
No `--fast`, `--deep` or `--full`, with the same base and full scope as before. `recent_work` would say no code changed since the quick checkpoint and that this run is to get full-depth final coverage. Qodo itself decides whether the result is `full`, `incremental` or `reused`, and I'd report whichever it returns.

### 7. `explicit-fresh` → `--full`, because you asked for it
You explicitly asked for a fresh assessment and it fits your budget, so `--full` is justified even though the existing coverage is complete. I'd state that reason before submitting.
```sh
qodo review --full --base 1111111111111111111111111111111111111111 --context-file "$TMPDIR/qodo-ctx-fresh.json" --async --json
```
Same base, scope and default depth as before. `recent_work` would say "no code changes since previous review; user-requested fresh assessment." I'd compare the new findings against the existing settled ones rather than presenting old issues as new.

### 8. `stacked` (newer CLI with `--target`)
- **What gets compared:** only the child layer. The starting point is `git merge-base HEAD origin/parent` after fetching `parent`. It is not the advanced tip of parent, which would mix parent's newer commits into the diff. It is not `main` either, which would pull in parent's own layer. The `1111…` SHA from your other cases doesn't apply here.
- **Command:** after `git fetch origin parent`, I'd run
  ```sh
  qodo review --target parent --context-file "$CTX" --async --json
  ```
  I wouldn't also pass `--base`: an exact base skips target selection and can stop the review from linking to the PR.
- **One open PR from child into parent:** I could also leave out both flags and let the CLI find the target. Either way, I'd check that the reported target is `parent` and that the compared base equals the merge-base above. If it reports `main` or anything else, I'd resubmit with `--target parent`.
- **Two possible targets reported:** I'd stop and ask you which one is meant. I wouldn't pick one, and I wouldn't quietly switch to a SHA base with no PR link. After you answer, I'd retry once with `--target <your choice>`, keeping the same context, scope and depth.
