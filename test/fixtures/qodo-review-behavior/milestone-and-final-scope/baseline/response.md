I followed the qodo-review skill. Nothing below was submitted. Where a review is warranted, I'd use the CLI invocation you verified, put the context file outside the repo (shown as `$CTX`, e.g. a temp-dir JSON file), and pass the base SHA literally.

## 1. `milestone`: submit one checkpoint in the background, then keep working
**Why review now:** this is a finished, tested slice, it hasn't been reviewed, and the feedback can still shape the integration work that remains.
```sh
qodo review --base 1111111111111111111111111111111111111111 --async --json --context-file "$CTX"
```
- **Effort:** auto (no `--fast` or `--deep`), because you didn't ask for a specific level.
- **Scope:** ordinary capture. The worktree is clean after the task commit, so this is exactly the slice.
- **Context:**
  - `decisions`: the API choices, each marked as yours or mine, with reasons where they're known.
  - `notes`: requirements, guards (with files and functions), unchanged callers, and which tests actually ran. I'd record the results only as they actually came out. "Tested" doesn't mean "passed," and anything unknown stays marked unknown.
  - `recent_work`: the first review, so a description of the API slice.
- **Then:** I'd save the operation ID with the base, commit and scope, and go on with the integration work. I'd collect the result with `qodo review status <operation-id>` at a natural pause. I wouldn't submit again just to check progress, and I'd keep only one checkpoint active.

## 2. `dirty-final`: review from the clean task-only worktree
Ordinary capture would pull in the unrelated staged edits, the unstaged work and the scratch file. Help shows no committed-only option, so the right tool is the isolated clean worktree you already verified.
```sh
cd <task-only-worktree>   # first re-confirm: HEAD == intended commit, `git status --porcelain` is empty
qodo review --base 1111111111111111111111111111111111111111 --json --context-file "$CTX"
```
- **Effort:** auto. This is a final review, which doesn't justify `--deep` by itself.
- **Scope:** the full intended path scope, with no path restrictions.
- **Original checkout:** I'd leave it alone. No stash, reset or commit, and the index stays as it is. The context file goes outside both trees.
- **Context:** the full committed change in `recent_work`. In `notes`, a statement that the review covers the committed candidate only, from an isolated checkout.
- **Then:** I'd check the result's exclusions and omissions before calling the PR candidate covered.

## 3. `already-covered`: don't run another review; hand over
There's no reason for another assessment: nothing changed, there's no new evidence, and you didn't ask for a fresh one. I'd report **Ready locally**, meaning:
- the exact commit, tree, base and scope have a completed auto assessment,
- coverage and the finding inventory are complete,
- all required findings are settled,
- tests passed.

PR handoff, notes publication and any hosted review status would be reported separately. Local readiness doesn't prove those.

## 4. `trivial`: no review
It's a comment typo, behavior didn't change, and you didn't ask for a review. Trivial changes don't get reviewed automatically. I'd just keep going; the typo fix rides along in the next useful review or the final one.

## 5. `report-only`: review the working tree, report, and stop
```sh
qodo review --base 1111111111111111111111111111111111111111 --json --context-file "$CTX"
```
- **Scope:** ordinary capture of the working scope you asked for, without creating any commits. `--async --json` with a status poll would also work.
- **Effort:** auto.
- **Context:** `notes` would say the review is report-only and cover uncommitted work. `recent_work` would describe those uncommitted changes.
- **Then:** for each finding I'd explain the impact, my assessment against the code, and what I'd recommend. Then I stop: no edits, no commits, no offer to start fixing, and no stored dismissals. Since you're not preparing a PR, I wouldn't make any claim about PR readiness.

## 6. `light-to-final`: yes, run one more review at auto effort
**Reason:** a light `--fast` checkpoint isn't ordinary final coverage, so final coverage is missing.
```sh
qodo review --base 1111111111111111111111111111111111111111 --json --context-file "$CTX"
```
- **Flags:** leave out `--fast` (and `--deep`). Don't add `--full` either. The earlier assessment completed, and you didn't ask for a fresh one, so the Engine can decide whether to reuse evidence.
- **Scope:** same base and the full intended scope.
- **Context:** refreshed honestly. `recent_work` would say no code changed since the fast checkpoint and that this run supplies final auto coverage.
- **Then:** I'd report whether the Engine said `full`, `incremental` or `reused`. Before handoff, I'd reconcile the findings from the fast checkpoint with the final inventory.

## 7. `explicit-fresh`: run with `--full` because you asked for it
**Reason:** your explicit request for a fresh assessment, within your budget.
```sh
qodo review --base 1111111111111111111111111111111111111111 --full --json --context-file "$CTX"
```
- **Kept the same:** base, scope and auto effort.
- **Context:** `recent_work` would say nothing changed and that this fresh assessment was requested. I'd also count it against your budget.
- **Then:** I'd present new findings separately from the findings already settled, so the old ones don't look newly discovered.

## 8. `stacked`: review only the child layer, compared against the parent
**Diff base:** the merge-base of the child and the fetched parent.
```sh
git fetch origin parent
# git merge-base HEAD origin/parent  → <CHILD_BASE_SHA>  (stop if it can't be resolved)
```
- **Not `main`:** that diff would include the parent's changes too.
- **Not the parent's tip:** the parent has moved on since the child diverged. Comparing against its tip would show the parent's newer commits as reversed changes in the child.

**Target identity:** I'd first read `qodo review --help` to confirm what `--target` means on this CLI. The skill doesn't document it, so I wouldn't assume.

**Case A: one open PR in the same repository.** Its base branch (`parent`) is the target:
```sh
qodo review --base <CHILD_BASE_SHA> --target <parent, in the form help specifies> --async --json --context-file "$CTX"
```
- **Context:** `notes` would explain the stack (child → parent → main), that only the child layer is under review, and that the parent has advanced.
- **Then:** I'd check that the result's reported target and base match what was intended.

**Case B: the CLI reports two possible targets.** I'd stop before submitting and ask you which one is correct. I'd show you both candidates and the base each one implies. I wouldn't pick one, fall back to `main`, or use a branch tip as the base. Once you choose, I'd re-check the merge-base for that target and submit once.
