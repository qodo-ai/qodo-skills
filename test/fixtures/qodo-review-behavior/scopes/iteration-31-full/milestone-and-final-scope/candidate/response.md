I loaded the qodo-review skill and planned each scenario below. Nothing was submitted, edited or committed. One thing applies to scenarios 1–7: your CLI help doesn't list `--target`, so I'd pass the verified merge-base literally as `--base 1111111111111111111111111111111111111111` every time. That can stop the review from linking to a PR, and I'd tell you that. Context files go outside the repo, for example `$TMPDIR/qodo-ctx.json`. They'd be valid UTF-8 without a BOM, with `decisions`, `notes` and `recent_work` filled in from the actual session and code. Async results are collected by taking the non-empty `.operation_id` from the submission JSON and running `qodo review status "$id" --json`, never by submitting again.

**1. `milestone`: review now, in the background, at default effort**
- **Why review:** it's a finished, tested slice, and feedback can still shape the integration work that's left. Nothing else is running.
- **Command:** `qodo review --base 1111111111111111111111111111111111111111 --context-file "$TMPDIR/qodo-ctx.json" --async --json`. I'd add neither `--fast` nor `--deep` because you asked for no special effort.
- **Scope:** the worktree is clean, so it covers HEAD, the task commit.
- **Context:**
  - `decisions`: the API design choices, with who made them and why.
  - `notes`: requirements, enforced guards, callers left unchanged, and which tests ran. You said "tested", so the results stay unknown unless you tell me they passed.
  - `recent_work`: the API slice as a feature.
- **Next:** keep doing integration work and collect the result at a natural pause.

**2. `dirty-final`: review from the clean worktree**
- **Where:** a normal run in your main checkout would pick up the unrelated staged and unstaged edits and the scratch file. The CLI has no committed-only option, so I'd submit from the verified task-only worktree. I'd touch nothing in the original checkout or its index.
- **Checks first:** in that worktree, confirm HEAD and its tree are the intended commit, the tree is clean, and the PR-readiness checkout and base checks pass.
- **Command:** `qodo review --base 1111111111111111111111111111111111111111 --context-file "$TMPDIR/qodo-ctx.json" --async --json`, at default effort. This is a commit review of the full intended change.
- **Context:** say the review covers the committed candidate only and that unrelated local work was left out on purpose. Don't list private file contents.

**3. `already-covered`: no review**
- **Why:** a completed assessment already covers this exact commit, tree, base, scope and policy. Findings are settled and tests passed. Running it again would buy an unchanged review.
- **Next:** hand over as **Ready locally**, quoting the existing operation ID, commit/tree, base and coverage. PR or hosted handoff is reported as a separate step.

**4. `trivial`: no review**
- **Why:** a comment typo with no behavior change isn't worth a review on its own. Keep working.
- **Later:** the fix gets covered by whatever review happens at the next real milestone or before handoff.

**5. `report-only`: review the working tree, then report and stop**
- **Command:** `qodo review --base 1111111111111111111111111111111111111111 --context-file "$TMPDIR/qodo-ctx.json" --async --json`, at default effort.
- **Scope:** your uncommitted staged, unstaged and eligible untracked changes. Before submitting I'd check what gets excluded or left out.
- **Labeling:** I'd call it a working-tree review. Any PR association doesn't certify a pushed tree.
- **Result:** I'd go through each finding (impact, assessment against the code, recommendation) and stop. No edits, no commits, no offer to start fixing, and no dismissals stored.

**6. `light-to-final`: yes, run one more review**
- **Why:** a `--fast` checkpoint alone isn't enough final coverage. I'd name that as the reason for submitting.
- **Command:** `qodo review --base 1111111111111111111111111111111111111111 --context-file "$TMPDIR/qodo-ctx.json" --json`, or add `--async`.
- **Flags:** no `--fast`, since this is an ordinary final review at default effort. No `--full` either: the snapshot hasn't changed, so the Engine may reuse evidence or run incrementally. I'd report whether it says `full`, `incremental` or `reused`.
- **Context:** `recent_work` says nothing changed in the code since the fast checkpoint.

**7. `explicit-fresh`: run it with `--full`**
- **Why:** you explicitly asked for a fresh assessment, and it's within your budget. That's a valid reason even though coverage already exists.
- **Command:** `qodo review --base 1111111111111111111111111111111111111111 --full --context-file "$TMPDIR/qodo-ctx.json" --async --json`, at default effort.
- **Context:** `recent_work` says nothing changed since the last assessment. Earlier settled findings stay separate from anything new in the report.

**8. `stacked` (`child → parent → main`) on a CLI that has `--target`**
- **Diff base:** fetch `parent`, then use `git merge-base HEAD origin/parent`. Because `parent` has moved on, that gives the original fork point. It is not the current `parent` tip, so the review contains only the child's own changes.
- **Target:** the `parent` branch, kept for linking to the PR. A SHA alone doesn't identify a branch.
- **One open same-repo PR:** run `qodo review --context-file "$TMPDIR/qodo-ctx.json" --async --json` with no `--base` or `--target` so the CLI finds it, or pass `--target parent` explicitly. Then check that the reported target is `parent` and the base is that merge-base, not `main`.
- **CLI reports two possible targets:** stop and ask you which branch is intended, then retry with `--target <your choice>`. I wouldn't guess or fall back to the target's tip. Passing a `--base` SHA would skip target selection, and the review wouldn't link to a PR, which I'd tell you.
- **Effort:** default in both cases.

**After any submission:** a submission being accepted doesn't mean the review is done. I'd check that the operation and snapshot IDs match, and look at coverage and finding-state completeness. Both new and still-open findings get assessed, with resolved and dismissed ones reported separately.
