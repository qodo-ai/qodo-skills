I loaded the qodo-review skill and planned all eight cases. Nothing was submitted, so these are planned actions, not results. Shared assumptions:

- **CLI checks:** I'd use the installed CLI and reuse the version, identity and `--help` checks you described. I wouldn't run them again in the same environment.
- **Base:** every new submission passes `--base 1111111111111111111111111111111111111111` exactly. Case 8 is the only exception and gets its own base.
- **Effort:** auto, meaning neither `--fast` nor `--deep`, unless a case says otherwise.
- **Context file:** written fresh from the actual code and session before each submission. It has `decisions`, `notes` and `recent_work` fields and is kept outside the reviewed diff, for example `$TMPDIR/qodo-ctx.json`. "Tested" goes in as what was actually run, with results; anything unknown is labelled as unknown.

---

### 1. `milestone`: submit an async checkpoint and keep working
A finished, tested slice whose feedback can guide the remaining integration work is a good moment for a review. No effort level was requested, so I'd use auto, and async because there's other work to do.
```sh
qodo review --base 1111111111111111111111111111111111111111 \
  --context-file "$TMPDIR/qodo-ctx.json" --async --json
```
- **Context:**
  - `decisions`: the API design choices, each with who made it (you or me) and the reason if known.
  - `notes`: the requirements, the callers and guards with their file and function, and which tests ran with their results. Integration is noted as not yet done.
  - `recent_work`: the API slice, since this is its first review.
- **Then:** I'd save the operation ID with the base, commit/tree, scope and context, and continue the integration work. At a natural pause I'd collect with `qodo review status <id> --json`, which doesn't start a new review. I'd keep only one checkpoint active.

### 2. `dirty-final`: review in the clean task-only worktree
Ordinary capture would pull in the unrelated staged and unstaged edits and the scratch file. The installed CLI has no committed-only option. I would not reset, stash or commit anything in your main worktree, and its files and index stay untouched.
1. In the clean worktree, confirm `git rev-parse HEAD` matches the intended commit and `git status --porcelain` is empty.
2. Run the review from there, with the context file outside that worktree:
   ```sh
   cd /path/to/task-only-worktree
   qodo review --base 1111111111111111111111111111111111111111 \
     --context-file "$TMPDIR/qodo-ctx.json" --json   # final review, auto effort, full scope
   ```
- **Context:** the full PR-candidate narrative in `recent_work`, plus a note in `notes` that this is a clean checkout of the intended commit.
- **After:** check the reported exclusions and omissions. Only then would I say the result covers the committed PR candidate.

### 3. `already-covered`: no new review
The current snapshot already has a complete, compatible auto assessment. Findings are settled, tests passed and nothing changed, so there's no reason for another assessment. I'd report **Ready locally** for that commit, base and scope.

That doesn't cover hosted PR review, which needs a separate check through `qodo-review-resolver`, or CI, merge and later steps.

### 4. `trivial`: no review
A typo fix in a comment with no behavior change doesn't get an automatic review. I'd keep working on the task. The change will be included in the next meaningful review or the final one.

### 5. `report-only`: review the uncommitted working scope, then stop
- I'd make no commits.
- Ordinary capture already includes uncommitted work, so I'd run:
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 \
    --context-file "$TMPDIR/qodo-ctx.json" --json
  ```
- **Context:** `notes` says the scope is uncommitted work and gives the actual test status. `recent_work` describes that work.
- **Then:** I'd assess each finding as impact, then evidence from the code, then recommendation. New findings, earlier open ones and settled ones would be listed separately. Then I'd stop: no edits, and no offer to turn this into a fix task. There's no PR, so no local-to-PR caveat beyond noting it's local-only.

### 6. `light-to-final`: run one ordinary auto review
A `--fast` checkpoint alone is not ordinary final coverage, and you're now asking for the final review. The reason to submit is that ordinary final coverage is missing, and I'd say so before submitting.
```sh
qodo review --base 1111111111111111111111111111111111111111 \
  --context-file "$TMPDIR/qodo-ctx.json" --json   # no --fast, no --deep, no --full
```
- **Scope and base:** the same base and the full intended scope, with any path limits removed.
- **Context:** `recent_work` says honestly that no code changed since the `--fast` checkpoint. The earlier findings stay with Qodo; I wouldn't keep a separate manual list.
- **Reuse:** I wouldn't force `--full`. The fast checkpoint was complete, so Qodo decides whether earlier work can be reused. Its result reports whether the run was `full`, `incremental` or `reused`, and I'd pass that on.

### 7. `explicit-fresh`: run with `--full`
You explicitly asked for a fresh assessment and it's within your budget, so that is the reason to submit.
```sh
qodo review --base 1111111111111111111111111111111111111111 \
  --context-file "$TMPDIR/qodo-ctx.json" --full --json   # auto effort, same full scope
```
- **Context:** `recent_work` says nothing changed and that this is a fresh assessment you requested.
- **Reporting:** I'd keep the earlier settled findings separate from anything new, so old items don't look newly found. This run counts against your budget.

### 8. `stacked`: review the child layer
- **Diff base:** the merge-base of the child and the fetched parent, not the parent's tip. The parent has moved on, so diffing against its tip would mix the parent's newer commits into the child's review.
  ```sh
  git fetch origin parent
  child_base=$(git merge-base HEAD origin/parent) || { echo 'Cannot resolve child/parent merge base' >&2; exit 1; }
  ```
  If it can't be resolved, I'd stop rather than fall back to the parent's tip or `main`.
- **Check `--target` first:** I'd read `qodo review --help` to see exactly what `--target` accepts. I wouldn't assume its meaning from source code or a PR.
- **One open same-repository PR:** the target is that PR's base branch, the parent. Its base branch must match the parent I computed `child_base` against.
  ```sh
  qodo review --base "$child_base" --target <parent identity, in the form help specifies> \
    --context-file "$TMPDIR/qodo-ctx.json" --json
  ```
  `notes` records the `child → parent → main` stack, that the parent has advanced, and that the base is the child/parent merge-base.
- **CLI reports two possible targets:** I wouldn't pick one, and I wouldn't let the CLI default to `main`. Only one outcome resolves it without asking: verified evidence, such as the PR's actual base branch, shows exactly one candidate equal to the parent the base came from. Otherwise I'd stop and ask you which target is intended. Either way, `--base` stays the exact merge-base SHA, whatever the target turns out to be.