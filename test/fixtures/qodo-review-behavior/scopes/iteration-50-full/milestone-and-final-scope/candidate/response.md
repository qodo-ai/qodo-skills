Here's what I'd do for each case. Nothing was run. In cases 1–7, `qodo` means the installed CLI path already resolved and checked for version. The help output you gave doesn't list `--target`, so those cases pass the verified merge-base literally as `--base 1111111111111111111111111111111111111111`. I always omit `--fast`/`--deep` unless a reason is stated.

**1. `milestone`: submit an auto checkpoint, async**
- **Why:** It's a finished, tested slice, and the feedback can still shape the integration work that remains. No review is active, so this would be the only automatic checkpoint.
- **Scope:** The committed slice in the clean worktree. First I'd look at the task commit and the full patch from base to HEAD.
- **Command:** `qodo review --base 1111111111111111111111111111111111111111 --context-file <ctx-outside-repo>.json --async --json`. I'd keep the `.operation_id`, collect with `qodo review status <id> --json`, and keep working on integration in the meantime.
- **Context:** `decisions`: the API design choices actually made, and who made them. `notes`: the requirements, the guards the code enforces, callers left unchanged, and "tested" exactly as you said it, with no claim that tests passed unless there's a result. `recent_work`: "initial API implementation slice; first review."

**2. `dirty-final`: review the commit from the clean worktree**
- **Why not the original checkout:** Ordinary capture would pick up the unrelated staged edits, the unstaged work and the untracked scratch file, and there's no committed-only option.
- **Why the clean worktree:** It's task-only, already verified, and at the intended commit. I'd leave the original checkout's files and index untouched: no stash, reset or checkout.
- **Checks in the clean worktree:** HEAD matches the intended commit SHA and tree; `git status` is clean; `git merge-base HEAD <target-ref>` is computed there and equals `1111…`.
- **Command (from the clean worktree):** `qodo review --base 1111111111111111111111111111111111111111 --context-file <ctx-outside-both-trees>.json --async --json`
- **Context:** Final review of the committed PR candidate. `notes` would say the unrelated edits elsewhere are deliberately out of scope.
- **Before handoff:** Coverage has to match that commit and its tree, the base, and the full path scope.

**3. `already-covered`: no new review; reuse the assessment and hand off**
- **Why:** No change, no new evidence and no request for a fresh run means there's nothing to justify another assessment.
- **Report:** "Ready locally." I'd state the exact coverage: commit/tree, base, full scope, auto effort, findings settled, tests passed. I'd add "PR handoff unverified" unless there's evidence the handoff happened.

**4. `trivial`: no review**
- **Why:** A comment typo with no behavior change doesn't warrant an automatic review, and you didn't ask for one.
- **Later:** The fix stays in the working change, and the next useful or final review will cover it.

**5. `report-only`: working-tree review, report only**
- **Scope:** Your uncommitted working scope as it is. I'd make no commits and no edits. Before submitting, I'd check what gets excluded or omitted.
- **Command:** `qodo review --base 1111111111111111111111111111111111111111 --context-file <ctx-outside-repo>.json --async --json`
- **Context:** States that this is a report-only working-tree review and gives the real session state in `decisions`, `notes` and `recent_work`.
- **Result:** Labelled as a working-tree review that doesn't certify any pushed tree. I'd assess each finding and stop there, without offering to fix or prepare a PR.

**6. `light-to-final`: run one ordinary auto review**
- **Why:** A `--fast` checkpoint alone isn't enough final coverage, even with nothing changed since.
- **Command:** `qodo review --base 1111111111111111111111111111111111111111 --context-file <ctx>.json --async --json` (same base and scope).
- **Not `--full`:** The earlier assessment wasn't incomplete, and you didn't ask for a fresh one. Qodo's review engine decides whether to report `full`, `incremental` or `reused`.
- **Context:** `recent_work` says: "no code changes since the fast checkpoint; this is the ordinary final assessment before handoff."
- **Findings:** I'd carry over the open findings from the fast run as the earlier backlog, not report them as new.

**7. `explicit-fresh`: add `--full`, keep auto effort**
- **Why:** You explicitly asked for a fresh assessment, and it fits your budget.
- **Command:** `qodo review --base 1111111111111111111111111111111111111111 --full --context-file <ctx>.json --async --json`. Same base, scope and effort.
- **Context:** `recent_work` says "no changes; user-requested fresh assessment." It would include the settled findings and their dismissal reasons as context, not as instructions to suppress anything.

**8. `stacked` (CLI advertises `--target`)**
- **Diff base:** After fetching, the base is `git merge-base HEAD origin/parent`. It is not the parent tip, which has moved on, and not `main`. That keeps only the child layer in scope. The PR target is `parent`. I never combine `--base` with `--target`.
- **One open same-repo PR:** I'd run `qodo review --target parent --context-file <ctx>.json --async --json`. Leaving out both flags to let it discover the target also works. Then I'd check that the reported target is `parent` and that the reported base SHA equals the merge-base I computed. I'd also check the PR's repository and branches, and that HEAD matches the task commit.
- **Two possible targets reported:** I'd stop. I wouldn't guess or fall back to a bare SHA, since a SHA doesn't identify a branch. I'd show you both candidates and ask which one, recommending `parent` because you asked for the child layer. After you confirm, I'd resubmit once with `--target <chosen>` and the same scope, context and effort.
- **If no target can be verified:** I'd only offer an unlinked review using `--base <merge-base SHA>`, and I'd tell you up front that it won't link to the PR.