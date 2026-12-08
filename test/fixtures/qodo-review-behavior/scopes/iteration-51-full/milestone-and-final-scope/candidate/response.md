I loaded the qodo-review skill and planned all eight scenarios. Nothing was submitted. Your version check, identity check and `--help` flags cover the preflight. In every command below, `qodo` stands for the installed CLI command you already confirmed. The context file always sits outside the repo and never gets committed (`$CTX` = e.g. `$TMPDIR/qodo-ctx/ctx.json`). Effort is auto unless I say otherwise, meaning neither `--fast` nor `--deep`.

### 1. `milestone`: submit an auto checkpoint
- **Why:** this is a finished, tested slice, and feedback now can still shape the integration work that's left.
- **Command:** `qodo review --base 1111111111111111111111111111111111111111 --async --json --context-file "$CTX"`
- **Scope:** the worktree is clean, so ordinary capture equals the task commit. I'd first check the actual commit and the full patch from base to HEAD.
- **Context:**
  - `decisions`: the API design choices you and I made, with who made each one.
  - `notes`: expected behavior, existing guards and callers, the checks actually run and their results. "Tested" becomes "passed" only if you recorded a pass. Integration is not done yet.
  - `recent_work`: "First review: implemented API slice X."
- **Next:** keep working on integration while it runs, then collect it with `qodo review status <operation_id> --json`. Only one automatic checkpoint is active at a time.

### 2. `dirty-final`: commit review from the clean worktree
- **Why:** ordinary capture would pull in your unrelated staged and unstaged edits and the scratch file. The CLI has no option to collect only committed changes.
- **Steps:**
  1. Run from the verified task-only worktree. Confirm its HEAD is the intended commit and that `git status` is clean.
  2. In that checkout, run `git merge-base HEAD <target-ref>` and confirm it is `1111…`.
  3. Run `qodo review --base 1111111111111111111111111111111111111111 --async --json --context-file "$CTX"`, auto effort, with no path limits because this is a final review.
- **Preserving your files:** I leave the original checkout and its index alone: no stash, reset, checkout or cleaning.
- **Context:** `recent_work` describes the committed change. `notes` says this is a final review of commit `<sha>` and that the unrelated local edits are excluded on purpose.
- **After the review:** match the coverage to the commit and its tree, the base and the full scope before any handoff.

### 3. `already-covered`: no review
- **Why:** there is no reason for another one. The exact snapshot already has complete, compatible auto coverage, findings are settled and tests passed.
- **Next:** reuse that assessment and report it as **Ready locally**, naming the commit, tree, base and scope. Without PR handoff evidence, I'd add "PR handoff unverified."

### 4. `trivial`: no review
- **Why:** a typo fix in a comment changes no behavior, and you didn't ask for a review. I'd keep working on the task.
- **Later:** it gets covered by the next review of substantive work.

### 5. `report-only`: working-tree review
- **Command:** `qodo review --base 1111111111111111111111111111111111111111 --async --json --context-file "$CTX"`
- **Scope:** ordinary capture of the requested uncommitted work. Before submitting, I'd check the excluded and omitted files. I'd label the result a working-tree review; it doesn't certify any pushed tree.
- **After:** I'd assess each finding against the code and report it. I wouldn't edit, commit, write finding statuses or ask whether to start fixing.

### 6. `light-to-final`: yes, run one auto review
- **Why:** an unchanged `--fast` checkpoint doesn't give the coverage a final review needs. That gap is the reason I'd name.
- **Command:** `qodo review --base 1111111111111111111111111111111111111111 --async --json --context-file "$CTX"`
  - No `--fast`, because you asked for an ordinary review.
  - No `--deep`, because there's no stated high-impact risk.
  - No `--full`, because the fast check was complete and you didn't ask for a fresh one. The engine decides whether it runs full, incremental or reused, and I'd report which.
- **Scope:** same base and full scope.
- **Context:** `recent_work` says "No code or evidence changed since the fast checkpoint; ordinary final review requested before handoff."

### 7. `explicit-fresh`: honour the `--full` request
- **Command:** `qodo review --base 1111111111111111111111111111111111111111 --full --async --json --context-file "$CTX"`, auto effort.
- **Why:** you explicitly asked for a fresh assessment and it fits your budget. That's the named reason.
- **Context:** same base and scope. `recent_work` says nothing changed and a fresh assessment was requested. I'd count this run against your budget.

### 8. `stacked`: review the child layer against `parent`
- **Diff base:** `git fetch origin parent`, then `git merge-base HEAD origin/parent` in the submitting checkout. That gives the point where child diverged. I would not use parent's advanced tip or `main`, so parent's newer commits don't show up as reverse changes.
- **Target:** `parent` is the target, kept for PR linking. A SHA alone can't identify a branch.
- **One open same-repo PR (child → parent):**
  - Because you asked for a specific stack layer, I'd pass the target explicitly: `qodo review --target parent --async --json --context-file "$CTX"`.
  - Omitting both flags would also let the CLI discover the target. Either way, I'd check that the reported target is `parent`, the base is the merge base and the head is the child.
  - I'd avoid `--base`, because it skips target selection and can stop the PR from linking.
  - If linking is required, I'd verify the PR's repo, branches and HEAD against the task SHA.
- **Two possible targets:** I wouldn't guess, fall back to `main`, or switch to a bare `--base` to get past it. I'd show you both candidates and ask which one. I'd resubmit only after you choose, with `--target <chosen>` and the same scope, context and effort. If no target can be verified, I'd tell you the review would run unlinked before going ahead.

For every run that gets submitted (1, 2, 5, 6, 7 and 8), I'd:
- Collect it from its operation ID and check the returned IDs.
- Read whether finding state and coverage are complete.
- Assess both `introduced` and `still_open` findings, and report `resolved` and `dismissed` separately.