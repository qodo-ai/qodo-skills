Here's what I'd do for each point. Nothing was run. Each command below uses the installed `qodo` invocation we already resolved. Every new submission sends a context file that I refresh from the actual session first. That file lives outside the reviewed tree, for example `"$TMPDIR/qodo-ctx-<task>.json"`, so it never ends up in the diff or a commit.

---

### 1. `milestone`: submit one auto checkpoint in the background, then keep working

A finished, tested slice whose feedback can shape the remaining integration work is a good time for a checkpoint. No review is active, so I'd submit one. The worktree is clean, so normal capture is exactly the task commit.

```sh
qodo review --base 1111111111111111111111111111111111111111 \
  --context-file "$TMPDIR/qodo-ctx-milestone.json" --async --json
```

- **Effort:** auto, so no `--fast` or `--deep`. You didn't ask for either, and slice size or being a milestone doesn't justify deep.
- **Context:**
  - `decisions`: the API design choices, with who made each and why, as far as we know.
  - `notes`: requirements, the guards that enforce them, unchanged callers, the tests actually run and their real results, and anything untested.
  - `recent_work`: the first review of this API slice, with its new endpoints and behavior.
  - The integration work still to do goes in as a stated non-goal, so the reviewer doesn't flag it as missing.
- **Next:** save the `operation_id` with the base, commit and scope. Carry on with the integration work. At natural pauses, check `qodo review status <id> --json`. I wouldn't submit a second review while this one is running.

### 2. `dirty-final`: review from the clean task-only worktree

Normal capture would pull in your unrelated staged edits, unstaged work and private scratch file. So it can't certify the committed PR candidate. Installed help has no committed-only collection option, so I'd use the verified clean worktree at the intended commit. I wouldn't touch your original worktree or index: no reset, stash or commit.

```sh
cd /path/to/verified-clean-worktree   # HEAD = intended commit, clean status confirmed
git merge-base HEAD origin/main       # expect 1111…1111; stop if different
qodo review --base 1111111111111111111111111111111111111111 \
  --context-file "$TMPDIR/qodo-ctx-final.json" --async --json
```

- **Effort:** auto, with full path scope and no path restrictions.
- **Context:** the PR candidate's decisions, notes and verification. `recent_work` covers what changed since any earlier review, or all the work if there was none.
- **Notes:** the context file stays outside both worktrees. When it finishes, I'd check the reported exclusions and omissions before claiming the candidate is covered.

### 3. `already-covered`: no new review

A completed auto assessment already covers the same commit, tree, base, full scope and policy. Findings are settled and tests passed, and nothing has changed since, so there's no reason to run another. I'd report it as **Ready locally** and hand over.

Two things stay separate from that claim:
- PR/notes binding goes through `qodo-review-notes` if you authorize it.
- Hosted Qodo status gets checked separately through `qodo-review-resolver`.

CI and merge remain their own gates.

### 4. `trivial`: no review

A typo fix in an internal comment changes no behavior, and you didn't ask for a review. That's not worth an automatic submission. I'd keep working. The fix gets included naturally in the next real checkpoint or final review.

### 5. `report-only`: review the uncommitted working scope, assess, then stop

```sh
qodo review --base 1111111111111111111111111111111111111111 \
  --context-file "$TMPDIR/qodo-ctx-report.json" --json
```

- **Scope and effort:** normal working-tree capture, which is safe as you described it, with auto effort. I'd add `--async` and poll if I wanted to do other work meanwhile.
- **Context:**
  - `notes` say this is uncommitted work under review-only instructions.
  - `recent_work` describes the uncommitted changes.
- **After:** I'd present each finding as impact, then my assessment against the code, then a recommendation, and stop there. No edits, no commits, and no turning it into an implementation task. I'd mention separately that a local working-tree review isn't a PR review.

### 6. `light-to-final`: yes, run one ordinary auto final review

A `--fast` checkpoint alone isn't ordinary final coverage, so final coverage is still missing. That gap is the concrete reason to submit again.

```sh
qodo review --base 1111111111111111111111111111111111111111 \
  --context-file "$TMPDIR/qodo-ctx-final.json" --async --json
```

- **Flags:** no `--fast`, no `--deep` and no `--full`. Same base and full scope as the checkpoint.
- **Reuse:** the Engine decides whether it can reuse or extend the light checkpoint, and reports `full`, `incremental` or `reused`. I'd report whatever mode it actually used.
- **Context:**
  - `recent_work` truthfully says no code changed since the fast checkpoint and that this is the ordinary final pass.
  - The checkpoint's open findings stay in the stored inventory. I wouldn't copy them out by hand.

### 7. `explicit-fresh`: run `--full`, because you explicitly asked for a fresh assessment

```sh
qodo review --base 1111111111111111111111111111111111111111 --full \
  --context-file "$TMPDIR/qodo-ctx-fresh.json" --async --json
```

- **Effort and scope:** auto, with the same base and scope as the existing coverage.
- **Context:** `recent_work` states that nothing changed and that this is a fresh assessment you requested.
- **Results:** I'd keep new findings, the earlier open backlog and settled findings separate. That way existing items don't look newly discovered. This run counts against your review budget.

### 8. `stacked`: compare the child against the parent branch, not `main`

The diff base is the merge-base of the child with the fetched parent, not the parent's tip and not `main`. Because the parent has moved on, using its tip would wrongly show its new commits as reversed changes in the child. Using `main` would pull the whole parent layer into the review.

```sh
git fetch origin parent
child_base="$(git merge-base HEAD origin/parent)" || { echo 'cannot resolve child/parent merge-base' >&2; exit 1; }
qodo review --base "$child_base" --target <target-identity> \
  --context-file "$TMPDIR/qodo-ctx-child.json" --async --json
```

- **Checking `--target`:** I'd read `qodo review --help` on that newer CLI to see exactly what form `--target` takes before using it. `--base` stays the exact merge-base SHA either way.
- **One open same-repo PR:** the target is that PR, whose base branch should be `parent`. I'd check that the PR's base branch is `parent` and its head is the child branch. Then I'd pass that identity as the help text describes.
- **Two possible targets:** I wouldn't guess or pick one. That would attach findings and coverage to the wrong layer. I'd stop before submitting, show you both candidates and ask which is the intended review target.
- **Context:** `notes` explain the `child → parent → main` stack, that the parent has advanced, and that only the child layer is being reviewed.

---

In short, only 1, 2, 5, 6, 7 and 8 would submit a review. I'd skip 3 because it's already covered and unchanged, and 4 because it's trivial.