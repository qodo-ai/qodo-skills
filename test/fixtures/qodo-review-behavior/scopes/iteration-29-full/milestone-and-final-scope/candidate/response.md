I loaded the qodo-review skill and planned each case without running anything. Everywhere below, `qodo` stands for the installed CLI you already checked. The version and identity checks count as done. "Auto" means passing neither `--fast` nor `--deep`, which is the default. Context goes in a JSON file outside the repo (shown as `$CTX`) with three fields: `decisions` (choices made and who made them), `notes` (requirements, guards, which checks ran and what they returned, open questions) and `recent_work` (what changed since the last review). The base is `BASE=1111111111111111111111111111111111111111`, written out in full.

### 1. `milestone`: submit one background review, then keep working
- **Why now:** this is a finished, tested slice, and the feedback can still shape the integration work that remains. That makes it a useful mid-work review.
- **Command:** `qodo review --base 1111111111111111111111111111111111111111 --async --json --context-file "$CTX"`
- **Effort and scope:** auto, because you didn't ask for quick or deep. Scope is the original worktree, which is clean after the commit.
- **Context:**
  - `recent_work`: "First review: implemented the API slice …"
  - `notes`: the API's expected behavior, its callers and guards, which tests ran and what they returned. If you only said it was tested, I'd record that and leave results as unknown.
  - `decisions`: each choice, marked as yours or mine.
- **Next:** keep the operation ID and continue the integration work. At a natural pause I'd check it with `qodo review status <operation-id>`. I won't start a second review while this one is running.

### 2. `dirty-final`: review from the clean worktree
- **Why not the original checkout:** a normal review would pick up the unrelated staged edits, the unstaged file and your untracked scratch file. This CLI version can't limit a review to committed changes only.
- **Checks first:**
  - In the clean worktree: HEAD and its file tree match the intended commit, and `git status` shows nothing.
  - The pre-PR checks on that commit.
  - The same file paths as the original change, with nothing missing.
- **Command:** `cd <clean-worktree> && qodo review --base 1111111111111111111111111111111111111111 --async --json --context-file "$CTX"` with auto effort. `$CTX` stays outside both checkouts.
- **Original checkout:** I wouldn't touch its files or index at all.
- **Context:** the final-review narrative, plus a note that the unrelated edits are deliberately left out.

### 3. `already-covered`: no new review
There's no reason to submit again: nothing changed, there's no new evidence, and you didn't ask for a fresh review. I'd reuse the completed auto review and report **Ready locally**. Publishing a PR or notes (via `qodo-review-notes`) and checking the hosted review are separate steps. I'd only do those if you authorize them.

### 4. `trivial`: no review
A comment typo with no behavior change isn't worth an automatic review. I'd keep going with the task.

### 5. `report-only`: review the working tree, report, then stop
- **Before submitting:** confirm that only the files you asked about are included, and that no secrets or context files would be swept in.
- **Command:** `qodo review --base 1111111111111111111111111111111111111111 --async --json --context-file "$CTX"` with auto effort.
- **Labeling:** I'd describe the result as a review of uncommitted working-tree code, not of a commit.
- **Then:** I'd assess every finding and recommend a fix, a dismissal with evidence, or further investigation. I wouldn't edit, commit or offer to implement anything.

### 6. `light-to-final`: go ahead with one auto review
- **Reason:** a `--fast` review alone doesn't count as final coverage.
- **Command:** `qodo review --base 1111111111111111111111111111111111111111 --async --json --context-file "$CTX"`
  - No `--fast` and no `--deep`.
  - No `--full`, so the review service can build on the earlier review if it qualifies.
- **Context:** `recent_work` says nothing changed in the code since the fast review. I'd report whether the service ran a full, incremental or reused review, and assess all open findings, old and new.

### 7. `explicit-fresh`: honor `--full`
- **Reason:** you explicitly asked for a fresh assessment, and it's within your budget.
- **Command:** `qodo review --base 1111111111111111111111111111111111111111 --full --async --json --context-file "$CTX"`
- **What stays the same:** base, scope and auto effort.
- **Context:** `recent_work` says there were no code changes and you asked for a fresh assessment. Earlier settled findings stay in Qodo's record; I wouldn't list them again by hand.

### 8. `stacked`: newer CLI with `--target`
- **Diff base:** after fetching, `git fetch origin parent`, the base is `git merge-base HEAD origin/parent`. That's the point where child split off, not parent's current tip, which has moved ahead. It's never `main`, and never the `1111…` base from the other cases.
- **Target branch:** the target is `parent`, which is how the review gets linked to the PR. A SHA can't name a branch, so I wouldn't pass `--base`. Passing it would skip target selection and lose the PR link.
- **One open same-repo PR (child → parent):**
  - Command: `qodo review --target parent --async --json --context-file "$CTX"`
  - Omitting both flags would also work, because the CLI would find that one PR. Naming `parent` pins the layer you asked for.
  - Afterwards I'd confirm the CLI reports `parent` as the target, the merge-base above as the base, and child's HEAD as the commit.
- **CLI reports two possible targets:** I'd stop and ask you which one, even though the stack suggests `parent`. Once you answer, I'd submit once with `--target <your choice>`. I wouldn't pick one myself or fall back to an unlinked `--base` review unless you agree and know it won't be linked to the PR.
