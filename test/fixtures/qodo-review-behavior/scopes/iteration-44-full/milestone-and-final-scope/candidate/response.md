Nothing below was run. These are plans only. Preflight is already done (version, identity, `--help`), so every command starts from the point of submission. `qodo` means the resolved installed CLI. `$CTX` is a context file kept outside the repo and its commits. It's UTF-8 JSON with `decisions`, `notes` and `recent_work`, and it records "tested" as tested. It doesn't claim tests passed unless they did.

---

**1. `milestone`: review now, default auto effort, run in the background**

- **Why now:** this is a coherent, tested slice, and the remaining integration work can use the feedback. This is a useful midwork checkpoint.
- **Scope:** the clean worktree at the task commit, compared against the verified merge base.
- **Effort:** leave out both `--fast` and `--deep`. You didn't ask for either, and nothing points to a high-impact risk.
- **Before submitting:** look at the commit and the full base-to-HEAD patch.
- **Commands:**
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 --context-file "$CTX" --async --json > "$TMP/submission.json"
  id=$(jq -er '.operation_id | select(type=="string" and length>0)' "$TMP/submission.json")
  qodo review status "$id" --json   # exit 2 = still running; poll, never resubmit
  ```
- **Context:**
  - Decisions: the API design choices, each with who made it (you or me) and the reason, or "rationale not recorded".
  - Notes: requirements, callers, existing guards, exactly which checks ran, and untested paths.
  - `recent_work`: "First review: implemented API slice X."
- **While it runs:** I keep working on integration and keep only this one checkpoint active. When it finishes, I assess both `introduced` and `still_open` findings, then fix the supported ones within the task.
- **Caveat:** `--base` skips target selection, so the run may not link to a PR. That's acceptable at midwork.

**2. `dirty-final`: commit review from the clean task-only worktree**

- **Why not the original worktree:** ordinary capture there would pull in the unrelated staged hunks, the unstaged file and your scratch file. There's no committed-only option, so I use the verified clean worktree instead.
- **Don't touch the original:** no stash, reset, checkout or `git add` there. Its working files and index stay exactly as they are.
- **Checks in the clean worktree first:**
  - `git rev-parse HEAD` matches the intended commit.
  - `git status --porcelain` is empty.
  - The `1111…..HEAD` patch contains only the task change.
- **Command (auto effort; being a final review doesn't justify `--deep`):**
  ```sh
  cd /path/to/clean-worktree
  qodo review --base 1111111111111111111111111111111111111111 --context-file "$CTX" --async --json > "$TMP/submission.json"
  # then review status "$id" --json, as in 1
  ```
- **Context:** a full summary of the work, verification results, and a note that this is the final pre-PR assessment of commit `<sha>`.
- **Before handoff:** completed coverage must match that commit and its tree, the base and the full scope.

**3. `already-covered`: no new review**

Completed auto coverage already matches the exact commit/tree, base, scope and policy. Findings are settled, tests passed and nothing has changed, so another run would just buy an unchanged assessment. I'd reuse it and report **Ready locally**, citing that coverage. I'd also say "PR handoff unverified" unless there's handoff evidence. No command.

**4. `trivial`: no review**

A comment typo with no behavior change isn't worth an automatic review, and you didn't ask for one. I keep working and fold it into the next substantive review.

**5. `report-only`: working-tree review, assess and stop**

- **Scope:** your uncommitted working scope, captured the ordinary way (staged, unstaged and eligible untracked files). No commits, no edits.
- **Before submitting:** check exclusions. After it finishes, check the reported omissions.
- **Command:**
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 --context-file "$CTX" --async --json > "$TMP/submission.json"
  ```
- **Context:** the intent of the changes, the checks actually run (or "unknown"), and that this is a report-only review of uncommitted work.
- **Result:** I label it as a working-tree review, not proof of any pushed tree. For each finding I give the impact, my assessment and a recommendation, then stop. I don't edit, and I don't offer to turn this into implementation work.

**6. `light-to-final`: yes, run one ordinary auto review**

- **Reason, stated up front:** the only coverage so far is an unchanged `--fast` checkpoint. That isn't enough final coverage for a handoff.
- **Settings:** same base and same full scope. Drop `--fast`, and don't add `--deep` or `--full`. The Engine decides whether it can reuse anything and will report `full`, `incremental` or `reused`.
- **Command:**
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 --context-file "$CTX" --async --json
  ```
- **Context:** `recent_work` says "No code changes since the fast checkpoint; requesting ordinary final coverage before handoff." The notes refresh the verification state.
- **Budget:** this run counts against your review budget.

**7. `explicit-fresh`: run with `--full`, since you asked**

- **Reason:** your explicit request for a fresh assessment is a valid reason even though nothing changed.
- **Settings:** same base and scope, auto effort.
- **Command:**
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 --full --context-file "$CTX" --async --json
  ```
- **Context:** `recent_work` says "No code changes since the last assessment; user requested a fresh full assessment."
- **After:** the run counts against your budget. I check that the Engine actually reports `full`, then compare the new findings with the settled ones.

**8. `stacked`: child layer of `child → parent → main`**

- **Diff base:** `git merge-base HEAD origin/parent`, after `git fetch origin parent`.
  - Not `1111…`, which is the merge base with main and would pull the parent's commits into the review.
  - Not the parent tip, which has moved since the child diverged and would show the parent's newer commits as reversed changes.
- **Target identity:** the branch `parent`, kept for PR linking. A SHA can't identify a branch.
- **Flags:** don't pass `--base`, because an exact base skips target selection.
- **Case A, one open same-repo PR (child → parent):**
  ```sh
  git fetch origin parent
  qodo review --target parent --context-file "$CTX" --async --json
  ```
  Leaving out both flags would let the CLI discover the target. I'd still pass `--target parent` because you asked for this specific layer. Afterwards I check that:
  - the reported target is `parent`;
  - the reported base equals `merge-base(HEAD, origin/parent)`;
  - the PR is the expected same-repo child → parent PR.

  If any of those don't match, I don't use that result.
- **Case B, the CLI reports two possible targets:** I stop, show you both candidates (for example `parent` and `main`), and ask which one you want. I don't guess, and I don't fall back to `--base` with a SHA. Once you answer, I resubmit once with `--target <your choice>`, with the same context and effort, and check the reported target and base again. If you'd rather go unlinked, I'd say so clearly. That would mean `--base <merge-base with parent>`, which reviews the right diff but may not link to the PR.