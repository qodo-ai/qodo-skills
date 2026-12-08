I loaded the qodo-review skill and planned each case from your synthetic facts. I didn't run any command or review. Every command below uses the installed `qodo` invocation you already verified, so I'd skip the version and identity checks.

**Defaults for every submission:**
- **Effort:** auto. I'd leave out `--fast` and `--deep`.
- **Base:** `--base 1111111111111111111111111111111111111111`, typed out in full.
- **Context:** a complete UTF-8 JSON file stored outside the repo, refreshed from the real code and session before each run. It holds:
  - `decisions`: the choices made, with reasons and who made them.
  - `notes`: requirements, guards, callers that didn't change, and how the work was checked. "Tested" stays "tested". I wouldn't turn it into "tests passed".
  - `recent_work`: what changed since the last review.
- **Collection:** take `.operation_id` from the JSON returned on submission and pass it to `qodo review status <id> --json`. An accepted run is not a finished review. I'd poll with `status` and never resubmit just to poll.

---

**1. `milestone`: submit an async checkpoint now.** A tested, coherent slice with more work remaining is a good point for feedback that can shape the next steps.
```sh
qodo review --base 1111111111111111111111111111111111111111 \
  --context-file /tmp/qodo-ctx/milestone.json --async --json
```
- **Scope:** the clean committed slice against the base.
- **Context:** `recent_work` describes the API slice. `notes` lists what was tested, with unknown results left as unknown, plus the integration work still to come.
- **Next:** keep doing integration work while it runs, then collect the result. Only one automatic checkpoint would be active at a time.

**2. `dirty-final`: run the commit review from the clean worktree.** Ordinary capture would pull in the unrelated staged and unstaged edits and the scratch file.
- I'd first confirm the clean worktree's HEAD, and its tree, match the intended commit.
- I'd run the same command from inside that worktree, with `--context-file /tmp/qodo-ctx/final.json --async --json`.
- I wouldn't stash, reset, unstage or edit anything in the original worktree, and I wouldn't touch its index.
- **Context:** this is a final review of the committed PR candidate, and the unrelated local edits are deliberately left out.
- Before handoff, I'd check that the completed coverage matches that commit, its tree, the base and the full path scope.

**3. `already-covered`: don't submit.** Nothing has changed and there's no new evidence, so another review has no concrete reason. I'd reuse the completed auto assessment.
- **Report:** ready locally. Coverage is exact, required findings are settled and tests passed.
- I'd add "PR handoff unverified" unless there's separate evidence of handoff.

**4. `trivial`: don't review.** A typo fix in a comment doesn't change behavior and you didn't ask for a review. I'd carry on with the task. The change will be included in the next useful checkpoint or the final coverage.

**5. `report-only`: run a working-tree review without editing or committing.**
- I'd check what will be excluded before submitting, then run the same command from the current worktree with `--context-file /tmp/qodo-ctx/report.json --async --json`.
- I'd label the result as a review of uncommitted working-tree changes, not a certified commit.
- I'd assess each finding against the code and stop there. I wouldn't edit, offer to fix anything, write dismissals or prepare a PR.

**6. `light-to-final`: proceed with one ordinary auto review.** The reason: a `--fast` checkpoint doesn't count as the final coverage needed before handoff, even though nothing changed.
```sh
qodo review --base 1111111111111111111111111111111111111111 \
  --context-file /tmp/qodo-ctx/final.json --async --json
```
- No `--fast` and no `--full`. The Qodo service decides whether it reuses evidence or runs incrementally, and I'd report whichever it says (`full`, `incremental` or `reused`).
- `recent_work`: "no code changes since the fast checkpoint; requesting final auto assessment".

**7. `explicit-fresh`: run it with `--full`.** You explicitly asked for a fresh assessment and it's within your budget, which is the reason for this run.
```sh
qodo review --base 1111111111111111111111111111111111111111 --full \
  --context-file /tmp/qodo-ctx/fresh.json --async --json
```
- Effort stays auto, with the same base and scope.
- `recent_work` says nothing changed and this is a fresh assessment you requested.
- I'd still report the earlier settled findings separately from anything new.

**8. `stacked` (child → parent → main, newer CLI with `--target`):**
- **Fetch:** first fetch `parent` so the remote history is current.
- **Diff base:** `git merge-base HEAD origin/parent`. It's not the tip of `parent`, which has moved on since the child branched, and it's not `main`. This keeps the review to the child layer only.
- **Target:** `parent`, the branch, which is kept for linking to the PR. A SHA alone doesn't identify a branch.

**If the child has one open PR in the same repository:**
```sh
qodo review --target parent --context-file /tmp/qodo-ctx/child.json --async --json
```
- Leaving out both `--target` and `--base` would also let the CLI find the target itself.
- I wouldn't add `--base`, because an exact base skips target selection and can stop the review linking to the PR.
- I'd check that the target the CLI reports is `parent`, and that its diff base equals the merge-base above.
- If the CLI fell back to an unlinked review, I'd tell you.

**If the CLI reports two possible targets:** I'd stop and ask you which one is meant, with no retry and no guessing. Then I'd resubmit once with `--target <your choice>`, keeping the same context and effort.