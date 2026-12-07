I couldn't find a documented flag for linking a review to a PR, so the command in situation 1 leaves that one spot to fill in from `qodo review --help`. No situation needs another review now: situation 1 waits on a push, and nothing changed after the results in situations 2–5. I didn't contact any service or edit any code.

## 1. `mixed-followup`

**Next action: commit only the two task changes, then wait. Don't submit yet.**

1. **Why another review is justified:** the code changed since review one. There's a fix for F-TIMEOUT and a new cancellation API. Use auto effort (no `--fast` or `--deep`) and don't add `--full`. Nothing requests a fresh assessment, and review one completed fully. The Engine decides whether it can review incrementally or must do a full run; report whatever mode it returns.
2. **Commit only the two task files**, naming them explicitly: `git commit -m "…" -- <timeout-fix file> <cancellation file>`. Naming paths commits just those files. `src/jobs/personal.ts` stays staged, and nothing gets reset or stashed.
3. **Keep `personal.ts` out of the review.** A normal run collects staged changes too, and `personal.ts` sits inside the `src/jobs` scope. Installed help has no committed-only mode, so the safe option is a separate clean checkout: `git worktree add <path outside the repo> <task-commit-SHA>`. That checkout contains exactly the task commit, without the staged file.
4. **Wait for the PR head.** The review must link to the open `feature/jobs` → `main` PR, and immediate binding is on. Submitting now would attach this result to the PR's older head commit. You haven't authorized a push, so pushing the commit is up to you. Until the hosted head equals the task commit SHA, nothing should be submitted.
5. **If the PR closes while you wait,** don't submit the linked review and don't move it to another PR. Report it as blocked. Refer to the PR as the repository name plus PR number, never by raw remote URL.

**Context to save outside both checkouts** (for example `$TMPDIR/qodo-ctx/session-context.json`). The decisions and notes are kept as they were. The notes gain one sentence recording that this round's tests passed. As you asked, `recent_work` replaces the old "before review one" entry, since it now covers only changes since review one.

```json
{
  "decisions": [
    "The user selected cooperative cancellation without breaking existing callers.",
    "The coding agent kept admission enforcement in src/jobs/worker.ts:runJob so all callers share the mandatory guard."
  ],
  "notes": "src/jobs/worker.ts:runJob rejects invalid input before dispatch. Original timeout finding F-TIMEOUT remains open pending semantic verification. New caller evidence: src/api/jobs.ts:startJob routes cancellation through runJob's admission guard. Cancellation tests passed; live load was not tested. Relevant tests for both of this round's changes passed.",
  "recent_work": [
    "Corrected the timeout handling flagged as F-TIMEOUT in the previous review; the fix has not been semantically verified and F-TIMEOUT remains open.",
    "Added a new cooperative cancellation API routed through runJob's admission guard; this round adds new behavior and is not fixes-only."
  ]
}
```

**Command to run once the hosted head matches.** Run it from the clean checkout, after checking that the PR is still open and its head equals the task commit:

```sh
qodo review --base 1111111111111111111111111111111111111111 \
  --context-file "$TMPDIR/qodo-ctx/session-context.json" --async --json \
  <PR-link flag(s) from `qodo review --help`, comparison branch: main> \
  -- src/jobs src/api
qodo review status <operation-id> --json   # exit 2 = still running; poll the same ID
```

- **Base:** the verified base is given literally. `git merge-base <task-commit> origin/main` should still return it; if not, stop.
- **Scope:** `src/jobs src/api` is kept because the scope hasn't changed.

**When the result comes back, check:**
- both completeness flags;
- that `personal.ts` doesn't appear among the collected files;
- the analysis mode;
- the context delivery report;
- the status of F-TIMEOUT under its original ID. Your claim that it's fixed doesn't settle it.

**If you only wanted a working-tree review:**
- No commit and no separate checkout. Review in place now, without waiting for the hosted head.
- `personal.ts` would then be collected, so add an exclusion: `-- src/jobs src/api ':(exclude)src/jobs/personal.ts'`. Then confirm the omission report shows it left out.
- Still pass the comparison branch the runtime needs, but don't present the result as covering the PR's commit. It covers a dirty tree that matches no pushed commit. Gaps for the PR handoff would be listed separately.

**Status now:** waiting on the push. Nothing has been reviewed for this round.

## 2. `old-backlog`

**Next action:** don't submit again. Nothing has changed, and the completed result with full coverage still applies.

**Context:** no new findings doesn't mean done. F-OLD is an earlier finding that's still open, not a new one, and it still needs action. You need to decide: fix it, defer it, or dismiss it with a reason.

**Status: Needs action.** Not ready.

## 3. `unsupported-repeat`

**Next action:** stop the loop. Make no code change and don't run another identical review.

**Context:** F-GUARD warns that a caller could skip the token check, which would let an unchecked request through. The current code shows every caller passes through the unchanged, mandatory token guard. So the concern is unsupported, and I'd recommend dismissing it as `false_positive`, citing that guard.

You authorized code fixes, not finding-status writes, so no dismissal is stored. Skipping it in conversation doesn't change its status.

**Status: Needs action.** F-GUARD stays open in the stored results until you authorize a dismissal. If you do, it would be recorded under the original finding ID and its local-review ID from `meta.local_review_ids`, then read back to confirm it was saved.

## 4. `helper-fixed`

**Next action:** no resubmission. Nothing changed after the completed result.

**Context:** F-HELPER is settled. Qodo reported it resolved with full coverage, current tests pass, and the helper fix blocks the unsafe input before it reaches the old line. That line being unchanged doesn't matter. F-REMAIN is still open from an earlier review and needs your decision on how to handle it.

**Status: Needs action.** Resolving one finding doesn't make the work ready.

## 5. `quote-gone`

**Next action:** don't call F-QUOTE fixed and don't dismiss it. Check the renamed code to see whether the unsafe path still exists. If changed code is then reviewed, its result decides.

**Context:** the quoted line disappearing after a rename only shows the code moved, not that it was fixed. There's no fix verdict and no evidence the unsafe path is gone.

**Status: Needs action.** F-QUOTE stays open under its original ID.