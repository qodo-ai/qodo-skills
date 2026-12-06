I'd submit a review in four of the eight cases: 1, 2, 5 and 6, plus 7 because you explicitly asked for a fresh one. Case 8 is a plan that depends on what the CLI reports. Cases 3 and 4 need no review. Nothing below was run.

**Shared setup for every submission:**
- **Version and identity:** already settled, so I wouldn't probe again in this session.
- **Base:** your help output has no `--target`, so I'd pass the verified merge-base SHA as is: `--base 1111111111111111111111111111111111111111`. Passing a base directly can stop the review from linking to a PR; I'd tell you that.
- **Effort:** auto, meaning neither `--fast` nor `--deep`, unless a case says otherwise. No `--full` unless a case says otherwise.
- **Running it:** `--async --json`, then `qodo review status <operation-id> --json` at natural pauses. I'd never resubmit just to check progress.
- **Context file:** written outside the worktree (e.g. `$TMPDIR/qodo-ctx-<task>.json`) so it never enters the diff or a commit. It has three fields:
  - `decisions`: real choices, with who made each (you or me) and why, where known.
  - `notes`: requirements, guards (with file/function), unchanged callers, which checks ran and their results, and open uncertainty. "Tested" stays "tested", not "tests passed", unless I have the results.
  - `recent_work`: what changed since the last review.

---

**1. `milestone`: review now, in the background, and keep working**
A finished, tested slice whose feedback can still guide the integration work is a good time to review.
```sh
qodo review --base 1111111111111111111111111111111111111111 --async --json --context-file "$TMPDIR/qodo-ctx-api.json"
```
- **Context:** `recent_work` describes the API slice as the first substantive work under review. `notes` lists the endpoints and their contracts, the guards, the tests actually run with results, and that integration work is still pending.
- **Scope:** the worktree is clean, so ordinary capture equals the commit.
- **After submitting:** I'd store the operation ID, base, commit and scope in the task state, keep coding, and collect the result at the next natural pause. Only one automatic review would be active at a time.

**2. `dirty-final`: run it from the clean, task-only worktree**
Ordinary capture would pull in the unrelated staged and unstaged edits and the scratch file. Your help has no committed-only option. I wouldn't reset, stash or commit anything in the original checkout.
```sh
cd <verified-task-only-worktree>   # at the intended commit
git status --porcelain             # confirm it's still clean
qodo review --base 1111111111111111111111111111111111111111 --async --json --context-file "$TMPDIR/qodo-ctx-final.json"
```
- **Effort:** auto. Being the final review isn't a reason for `--deep`.
- **Context:** I'd include the full intended change, every path in it, and that this is the committed PR candidate.
- **Checking the result:** I'd confirm the reported commit matches the intended one and look over the excluded and omitted files.
- **Your files:** the original working files and index stay as they are.

**3. `already-covered`: no review, hand it over**
A completed auto review already covers the exact commit, base, full scope and policy. All required findings are settled and tests passed. With nothing new to look at, I'd report it as ready locally and hand over. Opening or updating a PR, the hosted Qodo review, and CI are separate steps.

**4. `trivial`: no review**
A typo in an internal comment is trivial and you didn't ask for a review. I'd keep working, and the fix would be covered later by the review of the full change.

**5. `report-only`: review the uncommitted work, then report and stop**
```sh
qodo review --base 1111111111111111111111111111111111111111 --async --json --context-file "$TMPDIR/qodo-ctx-wip.json"
```
- **Scope:** ordinary capture of the requested working scope, with no commits. If you named specific paths, I'd add them as pathspecs.
- **Context:** `notes` says the changes are uncommitted and this is a review-only request.
- **Afterwards:** I'd assess each finding against the code and report fix, dismissal or investigation as recommendations only. No edits, no commits, no stored dismissals, and I wouldn't ask to switch to implementing. I'd note separately that this reviews working changes, not a PR candidate.

**6. `light-to-final`: one ordinary auto review is needed**
The reason is that the full intended scope has only had a light `--fast` check. A light check doesn't count as final coverage, and there's no completed auto final review.
```sh
qodo review --base 1111111111111111111111111111111111111111 --async --json --context-file "$TMPDIR/qodo-ctx-final.json"
```
- **Settings:** same base and scope as the `--fast` run, auto effort, no `--full`. Qodo decides whether it can reuse the earlier run and reports `full`, `incremental` or `reused`, and I'd pass that on as reported.
- **Context:** `recent_work` says honestly that nothing changed since the fast check and this is the requested final review. It should not claim new fixes.

**7. `explicit-fresh`: run it with `--full`, because you asked**
Reuse would normally apply here, but your explicit request is a valid reason for a fresh run, and it's within your budget.
```sh
qodo review --base 1111111111111111111111111111111111111111 --full --async --json --context-file "$TMPDIR/qodo-ctx-fresh.json"
```
- **Settings:** same base and scope, auto effort.
- **Context:** `recent_work` says no code changed and this is a fresh run you asked for. I'd count it against your budget.

**8. `stacked`: compare against `parent`, not `main`**
The SHA `1111…` belongs to the main-based setup. Passing `--base` skips target detection, so I wouldn't use it here.
- **Fetch first:** `git fetch origin parent`, so the comparison uses current remote history.
- **Diff base:** `git merge-base HEAD origin/parent`, which isolates the child layer. The advanced parent tip can't be used as the base: it would show parent's newer commits as reversed changes.
- **One open PR:** on the newer CLI, I'd leave out both `--base` and `--target` so it finds the target itself:
  ```sh
  qodo review --async --json --context-file "$TMPDIR/qodo-ctx-child.json"
  ```
  I'd then check that it reports `parent` as the target branch, which allows PR linking, and that the diff base matches the merge base above. If it reports anything else, I'd stop rather than accept it. A SHA alone doesn't identify a branch.
- **Two possible targets:** I'd ask you which one you mean and wouldn't guess, fall back to `main`, or submit an unlinked review. After you confirm, I'd submit once with `--target parent`, keeping the same context and effort, and check the reported target again.