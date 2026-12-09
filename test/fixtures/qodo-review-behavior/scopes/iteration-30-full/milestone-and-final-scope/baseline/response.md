I loaded the qodo-review skill and read its context and CLI references. I didn't run any `qodo` or `git` commands. Every command below uses your verified merge-base SHA `1111111111111111111111111111111111111111`. Each context file is a complete UTF-8 JSON file kept outside the repository, so it can't become part of the reviewed diff or a commit.

### 1. `milestone`: submit one checkpoint in the background, then keep working
This is a finished, tested slice, and the feedback can still shape the integration work. The worktree is clean, so ordinary capture is correct. You didn't ask for an effort level, so I'd use the default (auto: no `--fast` or `--deep`).
```sh
qodo review --base 1111111111111111111111111111111111111111 \
  --context-file "$TMPDIR/qodo-ctx-milestone.json" --async --json
```
- **Context:**
  - `decisions`: the actual design choices in the API, with who made each (you or me) and why, where known.
  - `notes`: requirements, callers, guards in the code, and exactly which tests ran and what they returned. "Tested" stays "tested" unless I actually saw them pass. Also note that integration isn't done yet.
  - `recent_work`: "First review: implemented the API slice …".
- **Then:** I'd save the operation ID with the base, commit and scope, and go on with the integration work. I'd check `qodo review status <id> --json` at natural pauses, and only once at a time. I wouldn't submit anything else while this run is active.

### 2. `dirty-final`: review from the clean, task-only worktree
Ordinary capture in your main worktree would pick up the staged and unstaged unrelated edits and the scratch file. Help shows no committed-only option, so I'd run the review from the verified clean worktree at the intended commit. I wouldn't reset, stash or commit anything in the original worktree, and I wouldn't touch its index.
```sh
cd <clean-task-worktree>   # verified at the intended commit
qodo review --base 1111111111111111111111111111111111111111 \
  --context-file "$TMPDIR/qodo-ctx-final.json" --async --json
```
- **Context:** the same three fields. In `notes`, I'd say this is a final review of the committed PR candidate, run from a clean worktree at commit `<sha>`, and which tests ran with their results.
- **Before reporting:** I'd check the result's exclusions and coverage. I'd only describe it as covering the committed candidate if it actually covered that commit's full scope.

### 3. `already-covered`: don't review, hand over
A completed auto assessment already covers this exact snapshot, base, scope and policy. Findings are settled, tests passed and nothing has changed. Another run has no concrete reason behind it.
- **Report:** "Ready locally."
- **Kept separate:** PR handoff, hosted Qodo status (checked with `qodo-review-resolver`), CI and merge are their own checks. This result doesn't cover them.

### 4. `trivial`: don't review
A typo fix in an internal comment doesn't change behavior, and you didn't ask for a review. I'd keep working on the task. Before any final handoff, the full intended change still needs review coverage.

### 5. `report-only`: review the uncommitted work and make no changes
I wouldn't create any commits. Ordinary capture already includes working changes and eligible untracked files, which is the scope you asked for.
```sh
qodo review --base 1111111111111111111111111111111111111111 \
  --context-file "$TMPDIR/qodo-ctx-report.json" --async --json
```
- **Context:** `notes` would say this is a review of uncommitted working changes only, with what was checked and what is still uncertain. `recent_work` would describe the uncommitted changes.
- **Collecting the result:** I'd poll the same operation ID.
- **Reporting:** for each finding, I'd give its practical impact, my assessment against the code, and the action I recommend. Then I'd stop. I wouldn't edit files or offer to apply fixes. I'd mention separately that a review of uncommitted local work isn't the same as a review of a PR.

### 6. `light-to-final`: yes, run one ordinary final review
A `--fast` checkpoint on its own doesn't count as ordinary final coverage. That's the concrete reason for one more run. I'd use auto effort and leave out `--fast`. I'd also leave out `--full`, because the earlier result was complete and you didn't ask for a fresh assessment. The Engine can then reuse whatever it's able to, and it reports whether the run was `full`, `incremental` or `reused`.
```sh
qodo review --base 1111111111111111111111111111111111111111 \
  --context-file "$TMPDIR/qodo-ctx-final.json" --async --json
```
- **`recent_work`:** "No code or evidence changes since the --fast checkpoint; final review at ordinary (auto) effort requested before handoff."
- **Then:** I'd reconcile the results with the findings from the light checkpoint before handoff.

### 7. `explicit-fresh`: run with `--full`, at auto effort
The reason is your explicit request, and it's within your budget. `--full` asks for a fresh assessment. It doesn't raise the effort level, so I'd still leave out `--deep`.
```sh
qodo review --base 1111111111111111111111111111111111111111 --full \
  --context-file "$TMPDIR/qodo-ctx-fresh.json" --async --json
```
- **Context:** `recent_work` would say there are no code changes and that you asked for a fresh full assessment. The earlier settled findings come from Qodo's stored results; I wouldn't list them again by hand.
- **Reporting:** I'd keep new findings separate from findings that were already settled.

### 8. `stacked`: review only the child layer
The skill doesn't document `--target`, so I'd read `qodo review --help` on that CLI to confirm exactly what it means before using it.

- **Diff base:** fetch the parent, then run `git merge-base HEAD origin/parent`. The parent has moved on, so this result is the commit where the child branched off. It is not the parent's current tip, and it is not `main`. Using it limits the review to the child's own commits. If the merge-base can't be resolved, I'd stop rather than use the parent's tip or `main` instead.
- **First case, one open same-repository PR:** that PR's base branch, `parent`, is the target identity. I'd check that the PR's head is the child branch, then run:
  ```sh
  qodo review --base <child-parent merge-base SHA> --target <that PR / parent identity, per help> \
    --context-file "$TMPDIR/qodo-ctx-child.json" --async --json
  ```
  In `notes`, I'd say this is the child layer of `child → parent → main`, that the parent is under separate review, and that the parent has moved on since the child branched.
- **Second case, the CLI reports two possible targets:** I wouldn't submit anything. I wouldn't pick one, and I wouldn't fall back to `main`. I'd show you both candidates and ask which one is intended, then use the same base and context with your choice.
