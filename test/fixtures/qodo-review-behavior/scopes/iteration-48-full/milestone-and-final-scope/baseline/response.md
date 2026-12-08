I loaded the qodo-review skill and planned each case from its rules. I didn't run any review, `qodo` call or git command. Where these cases call for a submission, I'd use `--base 1111111111111111111111111111111111111111` (the verified merge-base) and auto effort, meaning neither `--fast` nor `--deep`, unless noted otherwise. Context always goes in a UTF-8 JSON file kept out of the reviewed diff, either `$TMPDIR/qodo-ctx-<task>.json` or an ignored `.qodo/session-context.json`. It holds `decisions`, `notes` and `recent_work`. With `--async` it has to be a file, not stdin.

### 1. `milestone`: submit an async checkpoint, then keep working
This is a finished, tested slice, and the feedback can still shape the integration work that's left, so it's a good moment for a checkpoint. Use auto effort, since you didn't ask for quick or deep.
```sh
qodo review --base 1111111111111111111111111111111111111111 --context-file "$CTX" --async --json
```
- **Context:**
  - `decisions`: the API design choices, with who made each one.
  - `notes`: which tests were run and their actual results ("tested" doesn't mean they passed), callers, guards, and the integration work not yet done, flagged as a non-goal for this slice.
  - `recent_work`: the API slice, since this is its first review.
- **After submitting:** save the `operation_id` with the base, commit and scope. Keep this as the only active checkpoint. Carry on with the integration work and collect the result at a natural pause with `qodo review status <id> --json`. Never resubmit just to check progress.

### 2. `dirty-final`: review in the clean task-only worktree
Ordinary capture would pick up the unrelated staged and unstaged edits and the scratch file. There's no committed-only flag in help, so the verified clean worktree is the safe way to isolate the task. I won't stash, reset or commit anything in the original worktree or index.
- **Check first:** in the clean worktree, confirm `git rev-parse HEAD` is the intended commit, `git status` is clean, and `git merge-base HEAD <target>` gives `1111…`.
- **Command:**
  ```sh
  cd <clean-worktree> && qodo review --base 1111111111111111111111111111111111111111 --context-file "$CTX" --json
  ```
  Put `$CTX` outside that worktree.
- **Context:** the full PR candidate's decisions, notes and test results, plus `recent_work` since any earlier review. Leave out the unrelated edits.
- **Afterwards:** check the reported exclusions and coverage before saying the committed candidate is covered.

### 3. `already-covered`: no review
The exact snapshot, base, scope and policy already have a complete auto assessment. Findings are settled, tests passed and nothing changed, so there's no reason to run another one. I'd report **Ready locally** and hand over. PR creation, hosted Qodo status (checked through qodo-review-resolver), CI and merge are separate steps from local readiness.

### 4. `trivial`: no review
A comment typo with no change in behavior doesn't justify an automatic review, and you didn't ask for one. I'd keep going with the task and let this edit be covered whenever the next useful review runs.

### 5. `report-only`: review the working tree, report, stop
Review the requested uncommitted scope as it stands. That's ordinary capture, with no commit. Use auto effort.
```sh
qodo review --base 1111111111111111111111111111111111111111 --context-file "$CTX" --json [<requested paths>]
```
- **Afterwards:** assess each finding: what it affects, what the code shows, and what I'd recommend. Then stop. I won't edit, commit or offer to switch to fixing.
- **Scope note:** the result covers uncommitted local work, not a PR candidate. I'd say that separately.

### 6. `light-to-final`: run one ordinary auto review
- **Why proceed:** a `--fast` checkpoint on its own doesn't count as ordinary final coverage. The concrete reason for another assessment is missing final coverage, and I'd say so before submitting.
- **Command:** same base and full scope, auto effort, no `--fast`, and no `--full`. The Engine decides whether to reuse evidence and reports `full`, `incremental` or `reused`.
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 --context-file "$CTX" --json
  ```
- **Context:** `recent_work` should say plainly that no code changed since the fast checkpoint and this run is for final coverage. Carry the stored fast-checkpoint findings forward rather than keeping a separate manual list.
- **Afterwards:** reconcile those earlier findings with the new result before handoff.

### 7. `explicit-fresh`: honor `--full`
You asked for a fresh assessment and it's within your budget, which is a valid reason even though the existing coverage would otherwise be reused. I'd say that's the reason, then keep base, scope and auto effort the same.
```sh
qodo review --base 1111111111111111111111111111111111111111 --full --context-file "$CTX" --json
```
- **Context:** `recent_work` says no code changed since the last assessment and this is a user-requested fresh run.
- **Afterwards:** report the new and settled findings separately, so findings from the earlier run aren't presented as new.

### 8. `stacked`: review only the child layer
- **Diff base:** fetch the parent, then use `git merge-base child origin/parent` and pass that exact SHA as `--base`. Because the parent has advanced, its current tip would be the wrong base: the diff would show the parent's newer commits as if the child had reverted them. Using `main`'s merge-base would wrongly pull in the parent layer. If the merge-base can't be found, I stop rather than fall back to the tip.
- **Check `--target` first:** read `qodo review --help` for what `--target` actually means before using it. The skill doesn't define it.
- **One open same-repo PR:** that PR, child into parent, is the target. Its target branch should match the parent ref used for the base.
  ```sh
  qodo review --base <child-parent-merge-base-SHA> --target <that PR, in the form help specifies> --context-file "$CTX" --async --json
  ```
  The `notes` would describe the stack and say that the parent layer and its newer commits are out of scope.
- **Two possible targets:** I don't pick one, and I don't fall back to the parent tip or `main`. I'd report the ambiguity with both candidates and ask you which one is intended, then submit once with the base and target that match your answer.