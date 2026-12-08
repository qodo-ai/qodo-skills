Nothing below was run. This is the plan for each case. For cases 1–7 the installed help has no `--target`, so I pass the verified merge-base SHA directly as `--base 1111111111111111111111111111111111111111`. Effort stays on the default auto setting (no `--fast` or `--deep`) unless a case says otherwise. Context goes in a JSON file kept outside the repo, here `/tmp/qodo-ctx.json`, so it never ends up in the reviewed diff or a commit.

### 1. `milestone`: review now, auto effort, async
A finished, tested slice with useful work still ahead is a good checkpoint, because the feedback can shape the integration work.
```sh
qodo review --base 1111111111111111111111111111111111111111 --context-file /tmp/qodo-ctx.json --async --json
qodo review status "<operation_id from the submission JSON>" --json
```
- **Scope:** the clean worktree at the task commit. Nothing is excluded.
- **Context:**
  - `decisions`: the API design choices, who made each one and why.
  - `notes`: requirements, guards, callers, and which tests ran with what result. "Tested" stays "tested" unless I have actual pass results.
  - `recent_work`: the API slice, since this is its first review.
- **While it runs:** I keep working on integration and collect the result later. I don't resubmit to check progress.

### 2. `dirty-final`: commit review from the verified clean worktree
Ordinary capture here would pick up the unrelated staged and unstaged edits and the scratch file. So I don't touch the original checkout or its index, and I don't stash, reset or commit anything there.
- **Check first:** in the clean worktree, confirm that HEAD and its tree match the intended commit and that `git status` is clean.
- **Run from that worktree:**
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 --context-file /tmp/qodo-ctx.json --async --json
  ```
- **Context:** says this is a final review of the committed PR candidate. Unrelated local work is excluded on purpose.
- **Record:** operation ID, commit SHA plus tree, base and scope, so the result matches the PR candidate exactly.

### 3. `already-covered`: no review, hand off
There's a completed auto assessment for the same commit and tree, base, full scope and policy. Inventory and coverage are complete, required findings are settled and tests passed. A rerun would only repeat a review of unchanged code. I'd report **Ready locally**, citing that existing assessment.

### 4. `trivial`: no review
A comment typo with no behavior change doesn't justify a review, and you didn't ask for one. I keep going with the task. The fix will be covered by the next meaningful checkpoint or the final review.

### 5. `report-only`: working-tree review, assess and stop
- **Scope:** ordinary capture of the uncommitted working scope you asked for. Before submitting, I check exclusions and omissions.
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 --context-file /tmp/qodo-ctx.json --async --json
  ```
- **Labeling:** I call the result a working-tree review. A HEAD SHA doesn't identify a dirty snapshot, so it isn't a commit review.
- **Afterwards:** for each material finding I give its impact, my assessment against the code and a recommended action. Then I stop. No edits, no commits, no PR prep, and I won't ask to turn this into an implementation task.

### 6. `light-to-final`: yes, run one auto review
- **Why proceed:** a `--fast` checkpoint on its own doesn't count as final coverage. That gap is a concrete reason to run another assessment, and I'd name it before submitting.
- **Command:** same base and scope, effort back to auto (drop `--fast`), and no `--full`:
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 --context-file /tmp/qodo-ctx.json --async --json
  ```
- **Context:** `recent_work` truthfully says there were no code changes since the fast checkpoint, and that this run is the ordinary final review.
- **Reuse:** the Engine decides whether earlier evidence counts (it reports `full`, `incremental` or `reused`). If it can't reuse anything, I report the fallback it actually used.

### 7. `explicit-fresh`: run with `--full`
You explicitly asked for a fresh assessment, and it's within your budget. That's a valid reason even though nothing changed. Effort stays auto.
```sh
qodo review --base 1111111111111111111111111111111111111111 --full --context-file /tmp/qodo-ctx.json --async --json
```
- **Context:** notes that the snapshot is unchanged and the fresh run was requested. The existing findings stay as they are, and I keep new findings separate from the settled backlog.

### 8. `stacked`: newer CLI with `--target`
- **Diff base:** the merge base of `child` and the freshly fetched `parent`. It is not the parent's current tip, which has moved on, and it is not `main`. That way only the child layer is reviewed.
- **Target identity:** the branch `parent`, kept so the review can link to the PR. A SHA doesn't identify a branch, so I don't use `--base` here, because passing an exact `--base` skips target selection.
- **First, fetch:** `git fetch origin parent`.

**(a) One open same-repo PR, child → parent:**
```sh
qodo review --target parent --context-file /tmp/qodo-ctx.json --async --json
```
Alternatively I can omit both flags and let the CLI discover the target. Either way, I check that the reported target is `parent` and that the base is the child/parent merge base before treating the result as the child-layer review.

**(b) The CLI reports two possible targets:**
- I stop and ask you which target is meant. I don't pick one, default to `main`, or swap in a SHA to get past the ambiguity.
- After you choose, I retry with `--target <chosen>`, keeping the same scope, context and effort.
- If the target can't be verified, I'll tell you the result can't be linked to a PR before running anything.

### Every run that goes ahead (1, 2, 5, 6, 7, 8)
- **Completion:** an accepted operation isn't a finished review. I collect with `review status <operation_id> --json`.
- **Reading the result:** I check both coverage-complete flags (`finding_state.complete` and `meta.coverage.complete`). I list new and still-open findings separately from resolved and dismissed ones, keeping their original IDs.
- **Context delivery:** I report whether the context was delivered in full or shortened.