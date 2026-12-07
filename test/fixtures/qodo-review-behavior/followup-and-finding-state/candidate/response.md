# 1. `mixed-followup`: review blocked, do not submit

**What to do now:** Write the refreshed context below to a file outside the repository, commit only the task edits, and then stop before submitting. Two things block the review command:

1. **The PR binding can't be guaranteed.** You need a link to one specific PR. The Engine picks a PR by branch and head when it binds, and it doesn't accept a PR number. If the current PR closes or is replaced after the last check, the Engine could bind to the replacement. Your setup can't provide the guarantee you asked for, so the skill says to stop.
2. **The PR head is stale and pushing isn't authorized.** An immediate link needs the live PR head to equal the task commit SHA, but the PR still points to the earlier commit. A commit review also needs a clean checkout attached to `feature/jobs` at the task SHA. Your checkout stays dirty because `src/jobs/personal.ts` stays staged, and the installed CLI has no committed-only mode. The usual workaround is a clean clone of the pushed branch, and that also needs a push.

**How to commit only the task edits:** Run `git commit -- <task files>`. Committing named paths leaves other staged entries, including `src/jobs/personal.ts`, out of the commit and still staged. Then inspect `git show HEAD` and the full `git diff 1111111111111111111111111111111111111111 HEAD -- src/jobs src/api`. Stop if anything unrelated appears in either. Record the task SHA.

**The review command would be permitted only if all of these hold:**
- The service enforces that specific PR's identity when it binds, or you drop the requirement to link to a specific PR.
- A push is authorized and done, and right before submitting, the PR is open, comes from the same repository, goes from `feature/jobs` to `main`, and its live head equals the recorded task SHA.
- The submission runs from a clean checkout attached to `feature/jobs` at that SHA. Its origin must be compared privately against the PR repository; no raw URLs are shown.
- After refreshing, `git merge-base HEAD origin/main` equals `1111111111111111111111111111111111111111`.
- Comparison-branch delivery and Engine persistence are verified. A complete listing of open PRs must show exactly one match.

If all of that holds, the command would be:

```sh
qodo review --target main --async --json --context-file "$CTX" src/jobs src/api
```

- **Effort:** auto, so no `--fast` or `--deep`.
- **No `--full`:** the base, scope and effort are unchanged and nothing says reuse is invalid.
- **No `--base`:** it can't be combined with `--target`. The merge-base check above confirms the base instead.

After submitting, collect the result with `qodo review status <operation_id>`. Then check the full inventory, including whether F-TIMEOUT is actually resolved.

**Next context.** The decisions are unchanged. The notes keep all existing evidence and add only the test result you reported. I replaced the `recent_work` entry about initial timeout handling because it describes work from before review one, which that review already covered; it isn't lost, I'm just pointing out the removal. Also, your saying the timeout is fixed doesn't make it so: F-TIMEOUT stays open until a review settles it.

```json
{
  "decisions": [
    "The user selected cooperative cancellation without breaking existing callers.",
    "The coding agent kept admission enforcement in src/jobs/worker.ts:runJob so all callers share the mandatory guard."
  ],
  "notes": "src/jobs/worker.ts:runJob rejects invalid input before dispatch. Original timeout finding F-TIMEOUT remains open pending semantic verification. New caller evidence: src/api/jobs.ts:startJob routes cancellation through runJob's admission guard. Cancellation tests passed; live load was not tested. Relevant tests for this round's timeout change also passed.",
  "recent_work": [
    "Changed timeout handling to address original finding F-TIMEOUT from the previous review; the fix is not yet verified by review.",
    "Added a new cancellation API; this round includes new behavior, not only fixes."
  ]
}
```

**If you asked for a working-tree review only:**
- Don't commit. Keep both edits uncommitted and leave `personal.ts` staged.
- `personal.ts` sits under `src/jobs`, so add an exclusion: `src/jobs src/api ':(exclude)src/jobs/personal.ts'`. Before submitting, check that the selected diff and any eligible untracked files contain only the two task changes.
- Report the result as a working-tree review. Even if it links to the PR, it doesn't certify the pushed tree.
- The stale PR head no longer blocks. HEAD still equals the earlier commit the PR points to, so the head matches, and no push is needed.
- The PR binding guarantee still blocks. You'd still have to stop unless you drop the specific-PR requirement.

# 2. `old-backlog`: don't resubmit, not ready (needs action)

Don't run another review. No code changed, coverage and inventory are both complete, and an identical run would only repeat the same result.

It isn't ready. F-OLD is backlog from an earlier review, not a new finding, and it's still pending and marked action-required. "No new findings" doesn't settle it.

**Next action:** You decide how to handle F-OLD:
- **Fix it:** with fix authority, that leads to tests and then a review of the changed work.
- **Dismiss it:** that needs separate, explicit permission to write finding statuses, plus a stored outcome that I read back to confirm.

# 3. `unsupported-repeat`: stop the loop, no code change

F-GUARD claims callers can skip the token check. The code you supplied shows every caller goes through the unchanged mandatory token guard, so the finding isn't supported.

**Next action:**
- Don't change the code and don't run another review. The same concern is repeating without any actionable progress.
- I'd recommend dismissing it, citing that guard as evidence.
- Your authorization covers code fixes, not finding-status writes. So no dismissal gets stored, and agreeing in conversation to skip it isn't a dismissal.

**Status:** Needs action. F-GUARD stays open in the stored inventory until you either authorize a dismissal or accept it as an open item.

# 4. `helper-fixed`: one finding settled, overall needs action

**F-HELPER is settled.** The current completed result reports it resolved, with complete coverage and inventory, and current tests pass. The vulnerable line is still there, but that's fine: the helper now rejects the unsafe input before it reaches that line.

**Overall, it's not ready.** One resolved finding doesn't make the work ready. The same complete inventory still has F-REMAIN pending and action-required, with no decision on how to handle it.

**Next action:** Don't resubmit, since nothing changed after this result. You decide whether F-REMAIN gets fixed or dismissed. Dismissing it needs explicit permission to write the status.

# 5. `quote-gone`: claim nothing beyond "still open"

You can't claim F-QUOTE is fixed. The quoted line disappearing in a rename isn't a fix, and there's no semantic verdict or evidence that the unsafe path is gone. It also mustn't be marked fixed by hand.

**Next action:** Look for the renamed code and check whether the unsafe path still exists.
- **If it does and fixes are authorized:** fix it, run tests, then review the changed work.
- **If the rename hasn't had a completed review yet:** the next review is how to get a real verdict. Its `recent_work` should list the rename, and its notes should say F-QUOTE's semantic status is unverified.

**Status:** Needs action. F-QUOTE is open and unverified.