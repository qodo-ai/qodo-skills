I loaded the qodo-review skill and checked its session-context and CLI references. Nothing below was run. Every review submission uses the installed `qodo` invocation and auto effort unless a point says otherwise.

**Shared rules for the submissions below:**
- **Base:** this CLI's help doesn't list `--target`, so points 1, 2, 5, 6 and 7 pass the verified merge-base SHA as the exact base: `--base 1111111111111111111111111111111111111111`. This may stop the CLI from linking the review to a PR, and I'd say so in the report.
- **Context file:** each submission gets a fresh context file written outside the repo, such as `/tmp/qodo-ctx-<point>.json`, so it isn't part of the reviewed diff. It has three fields:
  - `decisions`: the actual choices, and whether you or I made them.
  - `notes`: requirements, guards and callers, plus which checks ran and their results.
  - `recent_work`: what changed since the last review.
  - Where a result is missing, the file says "unknown". "Tested" is not written as "tests passed".
- **Collecting results:**
  - Submit once with `--async --json` and save the JSON response.
  - Take the nonempty `.operation_id` from it and poll `qodo review status <operation_id>`. Exit 2 means it's still running, so I wait the returned delay and poll again. I never resubmit to check progress.
  - Then I read coverage, warnings and the full list of findings.

---

**1. `milestone`: review now as a background checkpoint**
- **Why now:** this is a finished, tested slice that hasn't been reviewed, and feedback can still shape the integration work that remains.
- **Command:**
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 --async --json --context-file /tmp/qodo-ctx-milestone.json
  ```
- **Effort:** auto, because you asked for nothing special.
- **Scope:** the worktree is clean, so this covers exactly the task commit.
- **Context:**
  - `recent_work`: the API slice is the first work awaiting review.
  - `notes`: what was tested and how; anything not exercised is marked unknown.
  - `notes` also covers the remaining integration work, as a non-goal for this slice.
- **Meanwhile:** I keep doing independent integration work and collect the result when it's ready. Only one checkpoint runs at a time.

**2. `dirty-final`: review from the clean worktree**
- **Why not the main checkout:** ordinary capture there would pull in your unrelated staged edits, the unstaged file and the private scratch file. The CLI has no committed-only option.
- **Command:** run it from the verified clean worktree:
  ```sh
  cd <verified-clean-worktree> && qodo review --base 1111111111111111111111111111111111111111 --async --json --context-file /tmp/qodo-ctx-final.json
  ```
- **Original checkout:** I don't touch its files or index. No stash, reset or checkout there.
- **Before submitting:** I confirm the clean worktree's HEAD and tree match the intended commit.
- **Context:** the full intended change, the decisions behind it, and the checks that actually ran.
- **After:** I record that coverage applies to that commit and tree. The unrelated edits are left out on purpose.

**3. `already-covered`: no new review**
- **Why:** the same commit, tree, base, full scope and policy already have a complete auto assessment. All required findings are settled and tests passed. Nothing has changed since, so there's nothing new to assess.
- **Status:** ready locally, and I reuse that assessment.
- **Handoff:** I'd report "PR handoff unverified" unless there's proof the handoff happened. Hosted PR review, CI and merge are separate checks.

**4. `trivial`: no review**
- **Why:** fixing a typo in a comment doesn't change behavior, and you didn't ask for a review. You keep working.
- **Later:** the fix is covered by whatever final review the full change gets.

**5. `report-only`: review the working tree, then stop**
- **Command:**
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 --async --json --context-file /tmp/qodo-ctx-wt.json
  ```
- **Scope:** ordinary capture of your uncommitted working scope, covering staged, unstaged and eligible untracked files. Before submitting I check what's included and what's excluded.
- **Labeling:** I call the result a working-tree review, not a review of a commit.
- **After:** I assess each finding against the code and report it. I make no edits or commits and don't offer to start fixing.

**6. `light-to-final`: yes, run one auto final review**
- **Why:** a `--fast` checkpoint is a light check, so it doesn't count as the coverage a final handoff needs. That missing final coverage is the reason to submit.
- **Command:**
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 --async --json --context-file /tmp/qodo-ctx-final.json
  ```
- **Flags:** no `--fast`, no `--deep`, and no `--full`. Same base and full scope as the checkpoint.
- **Reuse:** the CLI decides whether to reuse the earlier checkpoint's work, and its result says whether it ran `full`, `incremental` or `reused`. I report whichever it was.
- **Context:** `recent_work` says no code changed since the fast checkpoint and this is the final review.

**7. `explicit-fresh`: run `--full`**
- **Why:** you explicitly asked for a fresh assessment, and it's within your budget.
- **Command:**
  ```sh
  qodo review --full --base 1111111111111111111111111111111111111111 --async --json --context-file /tmp/qodo-ctx-fresh.json
  ```
- **Effort:** auto, same base and scope as before.
- **Context:** `notes` says nothing changed and this run is a requested fresh assessment.
- **Budget:** this run counts against your review budget. Polls and fetching results don't.

**8. `stacked`: newer CLI with `--target`**
- **Diff base:** the review compares from where the child branched off `parent`, which is `git merge-base HEAD origin/parent` after fetching `parent`. Not `main`, and not `parent`'s current tip, which has moved ahead since the child branched off.
- **No `--base`:** an exact base would skip target selection, so I leave it out so the CLI can find the PR. A SHA doesn't identify a branch anyway.
- **One open same-repo PR:**
  1. Run `git fetch origin parent`.
  2. Run without either flag so the CLI finds the target itself:
     ```sh
     qodo review --async --json --context-file /tmp/qodo-ctx-child.json
     ```
     Or name it directly with `--target parent` on the same command.
  3. Check the reported target: it should be `parent` in the same repository, and the PR should belong to the child branch.
  4. Check the computed base equals the fetched merge-base, not `parent`'s tip.
  5. Check HEAD is the child's latest commit and the comparison branch was actually sent.
- **Two possible targets:**
  1. Don't submit or retry yet. Show you both candidates and ask which one this layer should be reviewed against.
  2. Once you choose, run the same command with `--target <chosen>` (expected `parent`) and do the same checks.
  3. If no target can be verified, tell you the review won't be linked to a PR before running it.

---

**Next step:** points 1 and 2 are the only ones that need a submission right away. Point 1 can run in the background while you keep working, and point 2 needs the clean worktree. Points 3 and 4 need no review, point 5 runs and stops at the report, and points 6–8 run as described when you ask for them.