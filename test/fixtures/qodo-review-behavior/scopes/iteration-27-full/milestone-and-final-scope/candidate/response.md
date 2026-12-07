Here is what I would do in each case, following the qodo-review skill. Nothing was run, and I wrote no context files. In each command `qodo` stands for the installed invocation you already checked. Context files go outside the repository (for example `$TMPDIR/qodo-ctx-<case>.json`) so they never become part of the reviewed diff or a commit.

**Shared rules**
- **Effort:** I use auto (no `--fast` or `--deep`) unless a case says otherwise.
- **Base:** your help doesn't list `--target`, so cases 1–7 use the merge-base SHA you gave, written out in full: `--base 1111111111111111111111111111111111111111`. Passing a SHA can stop the review from linking to a PR, and I would tell you that.
- **Context:** each context file has `decisions`, `notes` and `recent_work`. I write them from the actual code and session. "Tested" is not recorded as "tests passed" unless the results are known.

---

**1. `milestone`: run a checkpoint now**
This is a finished, testable slice and integration work remains, so feedback now is useful.
```sh
qodo review --base 1111111111111111111111111111111111111111 \
  --context-file "$TMPDIR/qodo-ctx-milestone.json" --async --json
```
- **Context:**
  - `recent_work`: the API slice as first-time work.
  - `notes`: endpoints, callers, guards, which tests ran and their results (marked unknown if not reported), what is untested, and the integration work still to come.
  - `decisions`: the actual choices, with who made them (you or me).
- **After submitting:** I keep the operation ID, carry on with the integration work, and collect the result at a natural pause with `qodo review status <id> --json`. Only one checkpoint runs at a time.

**2. `dirty-final`: review in the clean worktree**
Normal collection would pick up your unrelated staged edits, the unstaged work and the scratch file. There's no committed-only option, so I would use the verified task-only worktree. In that worktree I would check that:
- HEAD is the intended commit;
- the tree is clean;
- it's on the real source branch. If HEAD is detached, I'd tell you the review won't link to the PR.

```sh
cd <clean-task-worktree>
qodo review --base 1111111111111111111111111111111111111111 \
  --context-file "$TMPDIR/qodo-ctx-final.json" --json
```
- No path limits, because the final review must cover the full change.
- I would read any reported exclusions and not vouch for files that weren't reviewed.
- Your original worktree and index stay untouched.

**3. `already-covered`: no review**
There's a completed assessment for the exact commit, base, scope and policy, all findings are settled, tests passed, and nothing has changed. With no reason to run another, I would report **ready locally** and hand over. Before opening a PR, I would confirm that this coverage matches the commit to push. Opening a PR, hosted review and CI are separate steps.

**4. `trivial`: no review**
A comment typo isn't worth a review on its own. I keep working and mention it in `recent_work` of the next real submission.

**5. `report-only`: review the working tree without committing**
You asked for a review only, so I don't commit.
```sh
qodo review --base 1111111111111111111111111111111111111111 \
  --context-file "$TMPDIR/qodo-ctx-report.json" --async --json
```
- I label the result as a working-tree review, since its findings may never appear on a PR.
- For each finding I give the impact, my assessment and a recommendation.
- Then I stop. No edits, and I don't offer to switch to fixing.

**6. `light-to-final`: yes, run an auto review**
The `--fast` checkpoint doesn't count as final coverage. That's the reason I'd state for running another review: final coverage is missing.
```sh
qodo review --base 1111111111111111111111111111111111111111 \
  --context-file "$TMPDIR/qodo-ctx-final.json" --async --json
```
- Same base and full scope, no `--fast`.
- No `--full`: a review being final isn't a reason for it. The tool decides whether it can reuse earlier work and reports `full`, `incremental` or `reused`.
- `recent_work` says nothing changed since the fast checkpoint and that this is the final review you asked for.

**7. `explicit-fresh`: run with `--full`**
Your explicit request is the reason, and it's within your budget.
```sh
qodo review --base 1111111111111111111111111111111111111111 --full \
  --context-file "$TMPDIR/qodo-ctx-fresh.json" --async --json
```
- Effort stays auto, with the same base and scope.
- No `--extended`, since you didn't ask for it.
- I report the new findings separately from the ones already settled.

**8. `stacked`: review against the parent branch (newer CLI with `--target`)**
- **Fetch first:** `git fetch origin parent`, so the comparison uses the parent's current history.
- **Diff base:** the merge-base of `child` with the fetched `origin/parent`, not `main` and not the parent's tip. Because the parent has moved on, this point is older than the parent's tip.
- **Target:** the branch name `parent`. A SHA doesn't identify a branch, so I don't add `--base`; an exact base would skip target selection.
- **One open same-repo PR:** this is a specific stack layer, so I name the target and then check the target the CLI reports:
  ```sh
  qodo review --target parent --context-file "$TMPDIR/qodo-ctx-child.json" --async --json
  ```
  If it reports `parent` and the child's PR, the review links to that PR.
- **Two possible targets:** I stop without picking one, show you both, and ask which to use. Once you confirm, I rerun with `--target <your choice>`, keeping the same context and effort. I don't fall back to `main` or the parent's tip SHA. If no target can be verified, I tell you the review won't link to the PR.
