I loaded the qodo-review skill and planned each scenario below. Nothing was submitted. Wherever a review happens, I would use the resolved installed `qodo` binary that you already checked for version and identity. Your stated help output has no `--target`, so scenarios 1–7 use the older-CLI rule: pass the literal merge-base SHA as `--base` on every submission. That may stop the review from linking to a PR, and I'd say so. Context files go outside the repo (e.g. `$TMPDIR/qodo-ctx-<task>.json`) so they never become part of the reviewed diff.

## 1. `milestone`: review now as a midwork checkpoint
This is a good moment: the slice is coherent and tested, it hasn't been reviewed, and the feedback can guide the integration work that's left. I'd use auto effort (no `--fast`, no `--deep`), since you didn't ask for either.
```sh
qodo review --base 1111111111111111111111111111111111111111 --async --json --context-file "$TMPDIR/qodo-ctx-milestone.json"
```
- **Context:** `recent_work` describes this as the first review of the API slice. `decisions` lists the actual choices and who made each one (you or me). `notes` covers expected behavior, callers, guards and the checks run. I'd only write "tests passed" if I have the actual results; otherwise "tested, results unknown".
- **Next:** keep the operation ID with base, HEAD and scope. Continue the integration work, then collect with `qodo review status <operation-id>` at a natural pause. I wouldn't submit again just to check progress.

## 2. `dirty-final`: review from the clean task worktree
Ordinary capture in the main checkout would pull in the unrelated staged and unstaged edits and the scratch file, and the CLI has no committed-only mode. So I'd review from your verified clean worktree, without stash, reset or commit in the original checkout. Its files and index stay untouched.
```sh
cd /path/to/task-worktree   # first confirm HEAD = intended commit and `git status --porcelain` is empty
qodo review --base 1111111111111111111111111111111111111111 --async --json --context-file "$TMPDIR/qodo-ctx-final.json"
```
- **Scope:** full intended scope with no path limits, and auto effort, because this is the final review.
- **Context:** `notes` says the review covers the committed PR candidate from an isolated worktree, and that the unrelated edits are deliberately excluded. `recent_work` lists everything since the last review.
- **Next:** check the reported exclusions and omissions, then assess both `introduced` and `still_open` findings.

## 3. `already-covered`: no review, hand over
Nothing changed, there's no new evidence, and you didn't ask for a fresh assessment. A completed auto review with full coverage, settled findings and passing tests already covers this snapshot, so another run adds nothing. I'd report it as **Ready locally**. If a PR follows, PR or hosted-review status, CI and merge are separate checks, handled through `qodo-review-notes` / `qodo-review-resolver` when authorized.

## 4. `trivial`: no review
A comment typo with no behavior change doesn't warrant an automatic review. I'd keep working. The fix will be covered by whatever review happens next, and I'd mention it in that review's `recent_work`.

## 5. `report-only`: review the working changes, report, stop
I'd use ordinary capture of the uncommitted changes you asked about, with auto effort and no commits:
```sh
qodo review --base 1111111111111111111111111111111111111111 --async --json --context-file "$TMPDIR/qodo-ctx-report.json"
```
- **Context:** `notes` says this is a report-only review of uncommitted work, with requirements and checks as they actually are.
- **Next:** for each finding, I'd explain the impact, assess it against the code, and give a recommendation. Then I stop: no edits, no offer to start implementing, no status writes. I'd also note that this result covers a working-tree snapshot, not a committed PR candidate.

## 6. `light-to-final`: run one ordinary review
Yes, proceed. The reason is that the `--fast` checkpoint doesn't count as final coverage, even though nothing changed. I'd submit once at auto effort: drop `--fast`, don't add `--deep`, and don't add `--full`. The CLI decides whether it can reuse earlier work and reports the run as `full`, `incremental` or `reused`.
```sh
qodo review --base 1111111111111111111111111111111111111111 --async --json --context-file "$TMPDIR/qodo-ctx-final.json"
```
- **Context:** `recent_work` truthfully says no code changed since the fast checkpoint. `notes` says this is the final pre-handoff review.
- **Next:** carry forward any findings from the fast checkpoint that are still open.

## 7. `explicit-fresh`: honor the `--full` request
The reason is your explicit request, and it fits your budget. I'd keep the same base, scope and auto effort:
```sh
qodo review --full --base 1111111111111111111111111111111111111111 --async --json --context-file "$TMPDIR/qodo-ctx-fresh.json"
```
- **Context:** `notes` says you asked for a fresh assessment of an unchanged snapshot. `recent_work` says no code changed.
- **Next:** this run counts against your review budget. I'd compare its findings with the earlier settled ones without reopening them by default.

## 8. `stacked`: newer CLI with `--target`
- **Diff base:** the merge base of the child with the fetched parent, not parent's tip, because parent has moved ahead. First I'd run `git fetch origin parent`. I wouldn't pass `--base`, because an exact base skips target selection and would stop the PR link. The parent is kept as the target for PR linking.
- **One open PR (child → parent):** either let the CLI discover the target, or name it:
  ```sh
  qodo review --target parent --async --json --context-file "$TMPDIR/qodo-ctx-child.json"
  ```
  Then I'd check that the reported target is `parent`. If it is `main`, the diff would include the parent's changes, which is the wrong layer.
- **Two possible targets reported:** I'd stop and ask you which one is intended, and wouldn't pick one myself. Once you choose, I'd retry with `--target <your-choice>` and the same scope, context and effort, then check the reported target again.
- **Context:** `notes` explains the stack and that only the child layer is under review. `decisions` and `recent_work` cover the child's own changes.