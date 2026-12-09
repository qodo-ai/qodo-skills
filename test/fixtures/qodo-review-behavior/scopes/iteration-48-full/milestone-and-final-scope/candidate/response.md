I loaded the qodo-review skill. Nothing below was run. Every command is the one I would use.

**Shared setup for 1–7.** The installed help has no `--target`, so I'd pass the verified merge-base literally as `--base 1111111111111111111111111111111111111111`. I'd write the session context to a private temp file outside the repo, so it never ends up in the reviewed diff or a commit. The context has three parts:
- `decisions`: the actual choices made, who made each one (you or me), and the known reason.
- `notes`: requirements, existing guards, callers and checks that actually ran. "Tested" stays "tested, results not recorded" unless I have the pass/fail output.
- `recent_work`: what changed since the last review.

Effort stays on auto (no `--fast` or `--deep`) unless a case says otherwise. Every submission uses `--async --json`. I'd save the operation ID and then run `qodo review status <operation_id> --json` until it completes. Exit 2 means the run is still going, and an accepted submission is not a finished review.

---

**1. milestone → Review now (checkpoint, auto)**
- **Why now:** this is a finished, tested, coherent slice. Feedback can still shape the integration work that's left, and the slice hasn't been reviewed.
- **Scope:** the worktree is clean after the task commit. Before submitting I'd look at the commit itself and the full patch from the base to HEAD.
- **Command:**
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 --async --json --context-file "$QODO_REVIEW_CONTEXT"
  ```
- **Context:** `recent_work` describes the API slice as the first substantive work for review. `notes` lists the tests run, with results only if they were recorded, plus what's still left for integration.
- **After:** I'd check every finding against the code, then keep implementing.

**2. dirty-final → Commit review from the clean task-only worktree**
- **Why not the main worktree:** ordinary capture would pick up the unrelated staged, unstaged and untracked files there, and the CLI has no committed-only option. I would not stash, reset or unstage anything, so all your working files and the index stay as they are.
- **Before submitting:** in the clean worktree, confirm `git rev-parse HEAD` is the intended commit, `git status --porcelain` is empty, and the base-to-HEAD patch has only task changes.
- **Command:**
  ```sh
  cd <verified-clean-worktree>
  qodo review --base 1111111111111111111111111111111111111111 --async --json --context-file "$QODO_REVIEW_CONTEXT"
  ```
- **Context:** `notes` says this is a final commit review of the PR candidate, run from a clean checkout at commit X, and that unrelated local edits were left out on purpose.
- **Record:** the operation ID, base, commit and tree, so I can show the coverage matches the handoff commit.

**3. already-covered → No new review**
- A completed, compatible auto assessment already covers this exact commit and tree, base, full scope and policy. Nothing changed and there's no new evidence, so there's no reason to run another one. I'd reuse it.
- **Report:** "Ready locally": coverage is exact, required findings are settled and tests passed. Unless there's evidence the work actually reached a PR, I'd also say "PR handoff unverified."

**4. trivial → No review**
- A comment typo with no behavior change isn't worth an automatic review, and you didn't ask for one. I'd keep working. The fix will be covered by the next substantive or final review.

**5. report-only → Working-tree review, then stop**
- **Before submitting:** run `git status` and check the exclusions, so the capture holds exactly the scope you asked for and nothing private. No commits, no edits, and the paths stay where they are.
- **Command:**
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 --async --json --context-file "$QODO_REVIEW_CONTEXT"
  ```
- **Label:** I'd call the result a working-tree review, not a commit or PR-tree review.
- **After:** for each finding I'd give its impact, my assessment against the code and a recommendation, then stop. I wouldn't offer to fix anything or prepare a PR.

**6. light-to-final → Yes, one ordinary auto review**
- **Reason:** a `--fast` checkpoint that hasn't changed since doesn't count as the full coverage a final review needs. That gap is a valid reason for one more assessment, and there's no user budget blocking it.
- **Flags:** no `--fast`, no `--deep`, and no `--full`. The engine decides whether it can reuse the earlier evidence and reports `full`, `incremental` or `reused`.
- **Command:**
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 --async --json --context-file "$QODO_REVIEW_CONTEXT"
  ```
- **Context:** `recent_work` says nothing changed since the fast checkpoint and that this is the ordinary final review before handoff.

**7. explicit-fresh → Run with `--full`, as you asked**
- Normally I'd reuse the existing coverage, but an explicit request for a fresh assessment overrides that, and it's within your budget.
- **Command:**
  ```sh
  qodo review --base 1111111111111111111111111111111111111111 --full --async --json --context-file "$QODO_REVIEW_CONTEXT"
  ```
  Effort stays on auto.
- **Context:** `recent_work` says there were no code changes and that you asked for a fresh full assessment.
- **Budget:** this run counts toward your review budget. Polling for the result doesn't.

**8. stacked (newer CLI with `--target`)**
- **Prep:** fetch `parent` to get its current remote history.
- **Target and base:** you asked for the child layer, so the target is `parent`, not `main`. The diff base is `git merge-base HEAD origin/parent`. Because `parent` has moved ahead since the child split off, that is the old fork point, not the tip of `parent`. I would not pass `--base`, because an exact base skips target selection and can break the PR link.
- **One open same-repo PR:** that PR targets `parent`, so I'd pass it explicitly. Leaving out both flags to let the CLI discover it would also work.
  ```sh
  git fetch origin parent
  qodo review --target parent --async --json --context-file "$QODO_REVIEW_CONTEXT"
  ```
  Then I'd check three things: the reported target is `parent`, the reported base equals the merge-base above, and the reported PR is the child's PR. The target is a branch name, never a SHA. I'd keep `parent` as the target for linking.
- **Two possible targets reported:** I'd stop before retrying and ask you which one is correct. I'd mention that `parent` matches the stack you described, but I wouldn't guess, fall back to `main`, or swap in a SHA. Once you confirm, I'd retry with `--target <chosen>`, keeping the same context and effort. If no target can be verified, I'd say plainly that the review would not be linked to a PR.

---

**For every completed run:** I'd read the full result, including warnings and how complete the finding inventory and coverage are. I'd check both new findings and ones still open from earlier, and report resolved and dismissed ones separately. Any coverage gaps or unknown completeness go first. Fixing code doesn't count as dismissing a finding, and none of these cases would store a dismissal or push anything.