The planning steps below follow the qodo-review skill. Nothing was submitted. Preflight is already covered by what you told me (compatible version, verified identity, checked help), so `qodo` below means your installed command. `B=1111111111111111111111111111111111111111` is your verified merge-base. For scenarios 1, 2 and 5–7 I pass it literally as `--base`.

Each context file is complete UTF-8 JSON with no BOM. It goes either at `.qodo/session-context.json` (with `.qodo/` ignored) or at a path outside the repo, so it never lands in the reviewed diff or a commit. I use a file rather than stdin because the runs are async.

---

### 1. `milestone`: submit an auto checkpoint now
A finished, tested slice whose feedback can still guide the remaining integration work is a good time for a checkpoint. You didn't ask for an effort level, so I'd use auto (no `--fast`, no `--deep`). The worktree is clean, so ordinary capture is the task commit.

```sh
qodo review --base 1111111111111111111111111111111111111111 --context-file "$CTX" --async --json
```
- **Context:**
  - `decisions`: the actual API design choices, with who made each one (you or me) and the known reason. Unknown reasons stay marked as unknown.
  - `notes`: expected behavior, callers, where guards are enforced, and that integration work isn't done yet. You said "tested", so I'd record which checks ran and their results. I wouldn't upgrade that to "tests passed" without seeing results.
  - `recent_work`: a description of the slice. This is the first review.
- **Next:** keep the operation ID and keep doing integration work. At natural pauses, collect with `qodo review status <id> --json`. Exit 2 means still running, so I'd respect `retry_after`. I wouldn't submit a second review while this one is running.

### 2. `dirty-final`: use the clean task-only worktree
Help shows no committed-only option. Ordinary capture in your main worktree would pick up the unrelated staged and unstaged edits and the scratch file. So I'd run the review from the verified clean worktree. I would not stash, reset or commit anything in the original, so its files and index stay as they are.

```sh
cd <clean-task-worktree>   # confirm HEAD = intended commit and `git status` is clean
git merge-base HEAD origin/main   # confirm it equals 1111…
qodo review --base 1111111111111111111111111111111111111111 --context-file /outside/ctx.json --async --json
```
- Auto effort. "Final review" alone doesn't justify `--deep`.
- **Context:** the PR's decisions, notes and verification state. `recent_work` covers changes since any earlier review, or the whole change if there was none. The file sits outside both worktrees.
- I'd record the operation ID along with the commit, tree and base. Before handing off, I'd check that the reported scope covers every intended path.

### 3. `already-covered`: no new review
Completed, compatible auto coverage exists for this exact snapshot, base, scope and policy. Findings are settled, tests passed, and nothing changed. So there's no reason for another assessment. I'd report **Ready locally**, citing that existing operation.

PR handoff, hosted Qodo status (checked via `qodo-review-resolver`) and CI are separate checks. Local readiness doesn't establish them.

### 4. `trivial`: no review
A typo fix in a comment with no behavior change isn't worth an automatic review. I'd keep working and include it when the next substantive slice gets reviewed.

### 5. `report-only`: review the working scope, then stop
No commits. Ordinary capture already includes your uncommitted and eligible untracked files, and you said that scope is safe.

```sh
qodo review --base 1111111111111111111111111111111111111111 --context-file "$CTX" --async --json
```
- Auto effort. The context marks this as a review-only request and says what has and hasn't been verified.
- **After:** I'd assess each finding against the code and recommend a fix, a dismissal or further investigation. Then I'd stop: no edits, no commits, no offer to turn it into an implementation task, and no stored dismissals. You didn't ask for a PR, so I'd only mention local-vs-PR differences briefly, kept apart from the findings.

### 6. `light-to-final`: yes, run one auto final review
The concrete reason is that **required final coverage is missing**: a `--fast` checkpoint is not ordinary final coverage. I'd keep the same base and full intended scope and drop `--fast`. I wouldn't add `--full`; whether it runs incrementally or reuses evidence is the Engine's decision.

```sh
qodo review --base 1111111111111111111111111111111111111111 --context-file "$CTX" --async --json
```
- **Context:** in `recent_work`, say that no code or evidence changed since the fast checkpoint and that this run is for ordinary final coverage. Carry the decisions and notes forward accurately.
- **After:** I'd reconcile the fast checkpoint's findings with this result. Then I'd report whatever the result says: `full`, `incremental` or `reused`.

### 7. `explicit-fresh`: run a fresh auto assessment with `--full`
Your explicit request is the reason for this run, and it fits your budget. I'd keep auto effort and the same base and scope.

```sh
qodo review --base 1111111111111111111111111111111111111111 --full --context-file "$CTX" --async --json
```
- **Context:** in `recent_work`, say that nothing changed since the last assessment and that you asked for a fresh one. Decisions and notes stay unchanged.
- This run counts against your review budget. I'd keep the earlier settled findings separate from anything new.

### 8. `stacked`: review only the child's layer
- **Diff base:** I'd fetch the parent and use `git merge-base HEAD origin/parent`, which is the point where the child diverged. I would not use the parent's tip or `main`. The parent has moved on, so diffing against its tip would mix the parent's newer commits into the child's diff. If the merge-base can't be found, I'd stop rather than fall back to the tip.
  ```sh
  git fetch origin parent
  child_base=$(git merge-base HEAD origin/parent) || exit 1
  qodo review --base "$child_base" --target <target as help defines> --context-file "$CTX" --async --json
  ```
- **Target, single PR:** I'd first read `qodo review --help` to see whether `--target` takes a branch, a PR or something else. Then I'd pass the identity of the child's one open same-repo PR, whose base branch is `parent`. `--base` still sets the exact comparison.
- **Target, two candidates:** I'd stop and show you both candidates. I wouldn't pick one, fall back to `main`, or submit anyway. I'd submit once you confirm which PR or target this layer belongs to.
- **Context:** the notes describe the stack (`child → parent → main`), say the parent has advanced and wasn't rebased in, and say this review covers only the child's own changes.