I loaded `qodo-review` and checked its context and CLI references. Nothing below was run. In every command, `qodo` stands for the installed CLI you already verified, and `BASE=1111111111111111111111111111111111111111` is your verified merge-base SHA, written out in full. I would keep context files outside the reviewed diff: either an ignored `.qodo/session-context.json` or a temporary path outside the repo.

### 1. `milestone`: submit one review in the background, then keep working
This is a useful moment to review: the slice is coherent and tested, it hasn't been reviewed, and the feedback can still guide the integration work. Because you didn't ask for a quick or deep review, I'd leave out both `--fast` and `--deep` so it runs at the default "auto" effort. The worktree is clean, so ordinary capture is accurate.
```sh
qodo review --base 1111111111111111111111111111111111111111 --context-file "$CTX" --async --json
```
- **Context to send:**
  - `decisions`: the API design choices, with who made each one (you or me) and the reasons we know.
  - `notes`: the requirements, the guards that actually enforce them (with file and function), callers that didn't change, and which tests ran with what results. Anything untested goes in as untested.
  - `recent_work`: "first review: implemented the API slice …".
- **After submitting:** I'd save the `operation_id` along with the base, commit/tree, scope and context, and only have this one review active. I'd carry on with the integration work and check the result at a natural pause with `qodo review status <id> --json`, while it's still available (normally about an hour). Checking status doesn't start a new review.

### 2. `dirty-final`: review in the clean worktree
Ordinary capture would include your unrelated staged and unstaged edits and the private scratch file, and the CLI has no option to collect committed changes only. So I'd use the verified task-only clean worktree at the intended commit, and I wouldn't touch the original worktree or the index (no stash, reset or commit).
```sh
cd /path/to/verified-clean-worktree
qodo review --base 1111111111111111111111111111111111111111 --context-file /tmp/<unique>/ctx.json --async --json
```
- **Effort:** auto, since this is a final review.
- **Context:** you're asking for a final review of the committed PR candidate. I'd include the commit SHA and the full scope, and say that the unrelated edits were left out on purpose.
- **Checks before relying on the result:** I'd look at what the CLI reports as excluded or omitted, and confirm the reviewed commit/tree matches the intended commit.

### 3. `already-covered`: no new review
The exact snapshot, base, scope and policy already have a completed auto review. Inventory and coverage are complete, findings are settled, tests passed, and nothing has changed since. Another review would cost a submission and add nothing. I'd report the work as **ready locally** and hand it over. Opening the PR, CI and hosted review are still separate steps.

### 4. `trivial`: no review
A typo fix in a comment doesn't change behavior and isn't worth an automatic review. I'd keep working on the task. If more substantive work follows, the typo fix can go in that later review's `recent_work`.

### 5. `report-only`: review the working changes, then stop
I'd use ordinary capture (working changes plus eligible untracked files) at auto effort, without creating any commits:
```sh
qodo review --base 1111111111111111111111111111111111111111 --context-file "$CTX" --async --json
```
I'd assess each finding against the code and present it as impact → assessment → recommendation. Then I'd stop: no edits, and no asking whether to switch to fixing. Separately, I'd note that a review of uncommitted code doesn't certify a future PR.

### 6. `light-to-final`: yes, run one normal final review
The reason is that coverage is missing: a `--fast` checkpoint isn't normal final coverage. I'd submit at auto effort, without `--fast` or `--deep`, using the same base and the full intended scope with any temporary path limits removed. I wouldn't add `--full`. The review engine decides how much of the checkpoint it can reuse, and the result says whether it ran as `full`, `incremental` or `reused`.
```sh
qodo review --base 1111111111111111111111111111111111111111 --context-file "$CTX" --async --json
```
In the context, `recent_work` would say that no code changed since the fast checkpoint and this is the ordinary final review before handoff.

### 7. `explicit-fresh`: use `--full` because you asked
Your explicit request is the reason for this run. Effort stays at auto, and base, scope and context stay the same:
```sh
qodo review --base 1111111111111111111111111111111111111111 --full --context-file "$CTX" --async --json
```
I'd count it against your review budget. Any finding it raises that was already settled would be reported separately from new ones.

### 8. `stacked`: review only the child layer
- **Diff base:** the merge-base of the child with the fetched parent branch, not with `main` and not the parent's current tip. Using `main` would pull the parent's changes into the review. Using the advanced parent tip would make the parent's newer commits show up as reversed changes in the child's diff.
  ```sh
  git fetch origin parent
  CHILD_BASE=$(git merge-base HEAD origin/parent) || { echo "cannot resolve child base" >&2; exit 1; }
  ```
- **One open same-repo PR:** the target is that PR's base branch, the parent. The skill doesn't document `--target`, so I'd confirm its exact meaning and value format in `qodo review --help` before using it, then run:
  ```sh
  qodo review --base "$CHILD_BASE" --target <parent target as help specifies> --context-file "$CTX" --async --json
  ```
  The context would describe the `child → parent → main` stack, note that the parent has moved ahead, and say the scope is the child layer only.
- **CLI reports two possible targets:** I'd stop before submitting and ask you which one is intended. I wouldn't pick one, fall back to `main`, or switch to the parent's tip. Whichever you choose, `--base` stays the child's merge-base with that target.
