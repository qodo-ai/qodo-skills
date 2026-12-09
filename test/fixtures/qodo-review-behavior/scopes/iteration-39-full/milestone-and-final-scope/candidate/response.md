I loaded the qodo-review skill and planned against it. Nothing was submitted. The installed CLI has no `--target` flag, so scenarios 1–7 pass the verified merge-base literally: `--base 1111111111111111111111111111111111111111`. Every context file goes outside the repo (for example `$TMPDIR/qodo-ctx-<name>.json`) and stays out of commits. Its fields are `decisions`, `notes` and `recent_work`. If you said something was tested, the notes say "tested", not "tests passed", unless you give me the results.

Every submission uses the same async pattern:
```sh
submission="$(qodo review --base 1111111111111111111111111111111111111111 \
  --context-file "$TMPDIR/qodo-ctx.json" --async --json)"
id="$(printf '%s\n' "$submission" | jq -er '.operation_id | select(type=="string" and length>0)')"
qodo review status "$id" --json     # exit 2 = still running; poll this, never resubmit
```
Then I'd check that the operation and snapshot match, read the warnings and `review_agent_comment`, and check coverage (`finding_state.complete`, `meta.coverage.complete`). I'd assess `introduced` and `still_open` findings, and list `resolved` and `dismissed` separately.

### 1. `milestone`: review now, default effort
- **Why now:** this is a coherent, tested slice, and the feedback can still shape the integration work that remains. No `--fast` or `--deep`, because you didn't ask for either and no specific risk calls for deep.
- **Scope:** the clean worktree at the task commit, against the base above.
- **Context:**
  - `decisions`: the API design choices, each marked as yours or mine.
  - `notes`: requirements, guards, callers, which checks ran and their results, and the integration work still to do (out of scope for now).
  - `recent_work`: "First review: implemented API slice X."
- **Command:** the async pattern above.
- I keep working on independent integration tasks while it runs, with at most one review active.

### 2. `dirty-final`: commit review from the clean worktree
- An ordinary capture from your main checkout would pull in the unrelated staged, unstaged and untracked files. The CLI has no committed-only option, so I'd submit from the verified task-only clean worktree:
  ```sh
  cd /path/to/clean-task-worktree     # verify HEAD = intended commit, git status empty
  qodo review --base 1111111111111111111111111111111111111111 \
    --context-file "$TMPDIR/qodo-ctx-final.json" --async --json
  ```
- I don't touch, stash or reset the original checkout's files or index.
- Effort is default: a final review alone doesn't justify `--deep`.
- I record the commit, its tree, the base and the full scope so coverage can be matched before PR handoff.
- **Context:** the full candidate's decisions, notes and test results. `recent_work` covers changes since any earlier review.

### 3. `already-covered`: no new review
None of the reasons for another review applies: nothing changed, there's no new evidence, and you didn't ask for a fresh one. I'd reuse the completed assessment.
- **Report:** ready locally. Coverage matches the commit, tree, base and full scope, the required findings are settled, and tests passed.
- **"PR handoff unverified"** unless there's evidence of the PR side. If authorized, publishing notes and checking the hosted review are separate steps (`qodo-review-notes`, `qodo-review-resolver`).

### 4. `trivial`: no review
A comment typo is trivial and you didn't ask for a review. I keep working. The change will be included in the next review that has a real reason to run.

### 5. `report-only`: working-tree review, no edits
- **Scope:** ordinary capture of the uncommitted working scope you asked for. Before submitting, I check what's excluded or omitted.
- **Command:** the async pattern above, run in place, with no commit beforehand. Default effort.
- **Labelling:** I call the result a working-tree review. It doesn't certify any pushed tree.
- **Context:** `recent_work` is "first review: uncommitted changes to …". Notes cover verification status and any unknowns.
- **After:** I assess each finding (fix, dismiss with evidence, or needs investigation) and stop. No edits, no commits, no offering to implement, no stored dismissals.

### 6. `light-to-final`: yes, one more review at default effort
- **Reason:** a `--fast` checkpoint doesn't count as final coverage.
- **Command:** the same base and scope as the checkpoint, with no `--fast`, `--deep` or `--full`. The Engine can then reuse evidence from the checkpoint and will report `full`, `incremental` or `reused`.
- **Context:** `recent_work` says "No code changes since the --fast checkpoint; requesting ordinary final coverage." Decisions and notes carry over.
- If the Engine can't reuse evidence, I report what it actually did instead.

### 7. `explicit-fresh`: `--full`, because you asked
```sh
qodo review --base 1111111111111111111111111111111111111111 --full \
  --context-file "$TMPDIR/qodo-ctx.json" --async --json
```
- **Reason:** your explicit request for a fresh assessment, within your budget. Effort stays default.
- **Context:** `recent_work` notes no changes since the last review and says this is a user-requested fresh run.
- **Reporting:** existing settled findings stay settled. I report only new or reopened findings as new.

### 8. `stacked`: newer CLI with `--target`
- **Diff base:** the merge-base of `child` with the fetched `origin/parent`. That's where the child branched off, not the tip of `parent`, which has moved on since. This reviews only the child's own changes.
- **PR target:** `parent`, not `main`.
- **No `--base`:** an exact base skips target selection and can stop the review from linking to the PR. I `git fetch origin parent` first.
- **Case A, one open same-repo PR:**
  ```sh
  git fetch origin parent
  qodo review --target parent --context-file "$TMPDIR/qodo-ctx-child.json" --async --json
  ```
  Leaving out both `--target` and `--base` would also work, letting the CLI find the target itself. I'd still pass `--target parent`, since you named the layer.
  - I check that the reported target is `parent`.
  - I check that the PR is same-repo and that its source and target branches, the new HEAD and the refreshed base match from the submitting checkout.
  - I check that the comparison branch was actually sent.
- **Case B, the CLI reports two possible targets:**
  - I don't pick one or fall back to a SHA, because a SHA doesn't identify a branch.
  - I show you both and ask which one is the child's PR target.
  - Then I resubmit once with `--target <chosen>`, keeping the same scope, context and effort.
  - If you don't resolve it, I don't submit this layer. Any review without a verified target would be reported as unlinked.