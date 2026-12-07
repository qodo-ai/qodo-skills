I loaded the qodo-review skill and planned from it. Nothing was run: no review, no git commands, no files written. In every command, `qodo` stands for the installed CLI you already checked, and `B=1111111111111111111111111111111111111111` is the verified merge-base. I'd pass that SHA literally as `--base` on every submission and never use the target branch's tip instead.

Every context file I send has three fields, filled from the real session:
- **`decisions`:** what was chosen and why, and whether you or I chose it.
- **`notes`:** requirements, guards in the code, unchanged callers, and which checks actually ran with what result. Anything unknown stays marked unknown.
- **`recent_work`:** what changed since the last review.

The file lives outside the reviewed diff (in `$TMPDIR`, or an ignored `.qodo/`) and never goes into a commit.

### 1. `milestone`: review now, in the background
A finished, tested slice whose feedback can still guide the integration work is a good checkpoint. You didn't ask for a quick or deep review, so I'd use the default "auto" effort:
```sh
qodo review --base 1111111111111111111111111111111111111111 --context-file "$TMPDIR/qodo-ctx.json" --async --json
```
- **Context:** the API slice's design choices with who made them, the requirements, which tests ran and their actual results, and the integration work still to come. `recent_work` describes the slice as its first review.
- **Then:** I'd save the operation ID with the base, commit/tree and scope, and keep working on integration. At a natural pause I'd collect with `qodo review status <id> --json` (exit 2 means still running) and read both new and still-open findings. I'd never submit a second review just to check progress.

### 2. `dirty-final`: review from the clean task-only worktree
Normal capture would sweep in the unrelated staged edits, the unstaged work and your scratch file, and the CLI has no committed-only option. So I'd run the review from the verified clean worktree:
```sh
cd /path/to/clean-worktree   # after confirming HEAD is the intended commit
qodo review --base 1111111111111111111111111111111111111111 --context-file "$TMPDIR/qodo-ctx.json" --async --json
```
- **Effort and scope:** auto effort and full path scope, because this is a final review.
- **Your files:** I wouldn't touch the original worktree or its index. No stash, reset or commit.
- **Context:** the PR candidate's commit SHA, the fact that unrelated edits were deliberately left out, and the real test results.
- **Afterwards:** I'd check any reported exclusions and treat the result as covering only that exact commit.

### 3. `already-covered`: no new review
The same commit, base, scope and policy already have a completed auto assessment, all findings are settled, tests passed and nothing changed. A new review has no reason to run, so I wouldn't spend one.
- **Report:** "Ready locally", naming the covered commit, base and scope.
- **Kept separate:** PR handoff, hosted Qodo review (checked with qodo-review-resolver), CI and merge are their own gates.

### 4. `trivial`: no review
A typo fix in a comment with no behavior change doesn't warrant one. I'd mention it in `recent_work` for whatever the next real review is, and keep going with the task.

### 5. `report-only`: review the working changes, no edits
```sh
qodo review --base 1111111111111111111111111111111111111111 --context-file "$TMPDIR/qodo-ctx.json" --async --json
```
- **Scope:** the requested uncommitted scope, with no commits made. Auto effort.
- **Then:** I'd collect the result and explain each finding: its impact, my assessment against the code, and what I'd recommend. Then I'd stop. No edits, and no offer to turn this into implementation work.
- **Limitation:** I'd say separately that a review of uncommitted work doesn't certify a future PR.

### 6. `light-to-final`: one more review, at auto effort
A `--fast` checkpoint doesn't count as normal final coverage, so missing final coverage is the reason to submit. I'd say that before submitting.
```sh
qodo review --base 1111111111111111111111111111111111111111 --context-file "$TMPDIR/qodo-ctx.json" --async --json
```
- **Flags:** no `--fast`, no `--deep`, no `--full`. Same base and full intended scope.
- **Context:** `recent_work` says honestly that no code changed since the fast checkpoint and this is the final auto review.
- **Then:** the review tool itself decides whether it can reuse earlier evidence, and I'd report whether it ran a full review, an incremental one or a reuse. If it reports a fallback or missing coverage, I'd say so. I'd also bring forward any findings still open from the fast pass.

### 7. `explicit-fresh`: run a new full review
You asked for a fresh assessment and it's within your budget, so that is the reason:
```sh
qodo review --base 1111111111111111111111111111111111111111 --full --context-file "$TMPDIR/qodo-ctx.json" --async --json
```
- **Effort:** stays auto, with the same base and scope.
- **Context:** notes that the request is a user-requested fresh assessment of unchanged code.
- **Report:** new findings kept separate from the already-settled ones.

### 8. `stacked`: review only the child layer
- **Diff base:** the fork point of child and parent, not main and not parent's current tip. Since parent has moved on, its tip would show parent's newer commits as reverse changes in the child's diff. After fetching I'd run `git merge-base HEAD origin/parent` and pass that SHA as `--base`. If it can't be resolved, I'd stop rather than fall back to the tip.
- **`--target`:** the skill doesn't document this flag, so I'd read `qodo review --help` on that newer CLI for what it means and what syntax it takes. An open PR doesn't prove the CLI supports it.
- **One open same-repository PR:** the target is that PR, whose base branch should be parent. I'd confirm that, then run:
  ```sh
  qodo review --base <child∧parent merge-base SHA> --target <that PR, in the form help documents> --context-file "$TMPDIR/qodo-ctx.json" --async --json
  ```
  Context would describe the `child → parent → main` stack and that only the child layer is under review.
- **Two possible targets:** I wouldn't guess, and I wouldn't default to main or the parent's tip. I'd show you both candidates and ask which one this child layer is for, then compute the base against that choice.
