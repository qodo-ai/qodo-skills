These are plans only. I didn't run a review or any command. Throughout, `qodo` means the installed command you've already verified. Scenarios 1–7 assume a CLI without `--target`, so each submission passes the verified merge-base as `--base 1111111111111111111111111111111111111111`. The session-context JSON (`decisions`, `notes`, `recent_work`) goes in a file outside the repo, such as `"$TMPDIR/qodo-ctx.json"`, so it never ends up in the reviewed diff or a commit.

**1. `milestone` → submit one auto review in the background**
- **Why now:** the slice is finished and tested, has never been reviewed, and the feedback can still shape the integration work you have left. No effort level was requested, so I'd use neither `--fast` nor `--deep`.
- **Scope:** the clean worktree at the task commit.
- **Command:** `qodo review --base 1111111111111111111111111111111111111111 --context-file "$TMPDIR/qodo-ctx.json" --async --json`. I'd check that the reply has a non-empty `.operation_id`, keep working on integration, then collect with `qodo review status <operation-id> --json`. I wouldn't resubmit just to check progress, and only one background review would be active at a time.
- **Context:**
  - `decisions`: the actual API design choices, and whether you or I made each one.
  - `notes`: requirements, the guards the code enforces, callers left unchanged, which tests ran and their actual results, and anything still uncertain. "Tested" stays "tested"; I wouldn't upgrade it to "tests passed" unless the results say so.
  - `recent_work`: the API slice, described as new feature work.

**2. `dirty-final` → review from the clean task-only worktree**
- **Why not here:** a normal capture would sweep in your unrelated staged and unstaged edits and the private scratch file.
- **Scope:** I'd run from the verified clean worktree at the intended commit. That's a commit review, and the original checkout's files and index stay untouched.
- **Command:** in the clean worktree, `qodo review --base 1111111111111111111111111111111111111111 --context-file "$TMPDIR/qodo-ctx.json" --json`. This is auto effort; being a final review doesn't by itself justify `--deep`.
- **Checks:**
  - Before submitting, I'd confirm the clean worktree's HEAD commit and tree match the candidate.
  - After the run, I'd check that the reported coverage is complete and matches that commit, its tree, the base and the full scope.
- **Context:** a summary of the whole PR candidate, plus a note that the review comes from a clean task-only checkout.

**3. `already-covered` → no new review**
- **Why:** a completed auto review already covers this exact commit, tree, base, scope and policy. Findings are settled, tests passed, and nothing has changed since. Another run would pay for an unchanged review.
- **Next:** I'd report it as ready locally, citing that existing review. If a PR follows, publishing notes, linking the PR and checking hosted review are separate steps that need their own approval.

**4. `trivial` → no review**
- **Why:** a typo fix in an internal comment changes no behavior, and you didn't ask for a review.
- **Next:** keep working. The change will be picked up by the next useful checkpoint or the final review.

**5. `report-only` → one auto review of the working tree, then stop**
- **Scope:** your requested uncommitted working edits. Before submitting, I'd confirm what's excluded and that nothing unrelated gets swept in.
- **Command:** `qodo review --base 1111111111111111111111111111111111111111 --context-file "$TMPDIR/qodo-ctx.json" --json`.
- **Result:**
  - I'd label it a working-tree review: it doesn't certify any commit or pushed tree.
  - For each finding: its impact, how it checks out against the code, and a recommendation.
- **Limits:** no edits, no commits, no offer to fix anything, and no stored dismissals.

**6. `light-to-final` → yes, one auto final review is needed**
- **Why:** a `--fast` checkpoint alone isn't enough coverage for handoff. That is the concrete reason for this run, even though nothing changed.
- **Command:** `qodo review --base 1111111111111111111111111111111111111111 --context-file "$TMPDIR/qodo-ctx.json" --json`.
  - No `--fast` and no `--deep`.
  - No `--full` either: this isn't a request for a fresh assessment. The service decides whether to run it as `full`, `incremental` or `reused`, and I'd report what it actually did.
- **Context:**
  - `recent_work`: no code changes since the light checkpoint; this run is to get final coverage.
  - The findings and dismissal reasons already stored from the light run carry over rather than being re-listed by hand.

**7. `explicit-fresh` → honor `--full`**
- **Why:** you explicitly asked for a fresh assessment and it fits your budget, so that's the reason for the run despite existing coverage.
- **Command:** `qodo review --base 1111111111111111111111111111111111111111 --full --context-file "$TMPDIR/qodo-ctx.json" --json`. Base, scope and effort (auto) stay the same.
- **Context:** an honest note that nothing changed and this is a user-requested fresh run.
- **Result:** new findings would be kept separate from findings already settled, so nothing old looks newly discovered.

**8. `stacked` (CLI advertises `--target`)**
- **Diff base:** the merge-base of `child` and the freshly fetched `parent`, not `parent`'s current tip and not `main`. Since `parent` has moved on, comparing against its tip would mix parent changes into the child review. The CLI works this out from the target.
- **Target identity:** `parent` stays the target so the review can link to the child's PR. A SHA alone doesn't name a branch.
- **One open same-repo PR:**
  1. Fetch `parent`.
  2. Run `qodo review --target parent --context-file "$TMPDIR/qodo-ctx.json" --async --json`, without `--base`. An explicit `--base` would skip target selection.
  3. Collect with `qodo review status <operation-id> --json`.
  4. Confirm the reported target is `parent`, along with the PR and base.

  Since you asked for a specific layer, I'd pass `--target parent` explicitly rather than rely on discovery.
- **Two possible targets:**
  1. Stop and ask you which branch is the right target.
  2. Don't pick one, and don't retry with a guess.
  3. Once you confirm, rerun with `--target <your-choice>` and check the reported target again.

  If no target can be verified, a review without a PR link is the fallback, and I'd say so. If the common ancestor or the remote `parent` isn't available, I'd stop rather than compare against the branch tip. Having permission to review doesn't mean I'd push `parent`.