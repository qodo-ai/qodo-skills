# Qodo review plan for the five review-loop cases

## 1. `mixed-followup`: don't submit

**Next action:** Stop before submitting. The review must link to one specific open PR, but the Engine picks a PR by branch and head when it binds, and it doesn't accept a PR number. If that PR closes or is replaced after my last check, the Engine could bind to the replacement or to nothing. No check I run beforehand can rule that out. Requiring the comparison branch only guarantees the branch gets sent, not which PR is chosen.

The current setup has two more blockers:

- **The PR head won't match.** A task commit would exist only locally, while the PR still points to the earlier commit. Linking a commit review needs both heads to equal the task commit, and no push is authorized.
- **This checkout can't capture only the commit.** The help has no committed-only mode. `src/jobs/personal.ts` is staged under `src/jobs`, so the `src/jobs src/api` path filters would still pick it up. A clean checkout attached to `feature/jobs` at the task commit would need the remote branch to point there first, which also needs a push.

**When the command would be allowed:**
1. **Service-side PR enforcement.** The service enforces this PR's identity when it binds and refuses to bind to no match or the wrong PR. Only this closes the close-or-replace race, and the current Engine doesn't offer it. Without it, the command is never allowed under your requirement.
2. **Task-only commit.** Only the timeout fix and the cancellation API are committed, for example with `git commit --only -- <task paths>`. That leaves `personal.ts` staged and outside the commit. Then:
   - check with `git show` that the commit has both task changes and nothing else;
   - check that the full patch from `1111111…` to the task commit, limited to `src/jobs src/api`, has no unrelated work.
3. **Authorized push.** A push is approved, and afterwards the PR is re-read and confirmed:
   - still open, in the same repository (not a fork);
   - source `feature/jobs`, target `main`;
   - hosted head equals the task commit.
4. **Clean submitting checkout.** It's attached to `feature/jobs` at the task commit, its canonical origin matches the PR repository (compared privately, never printed), and `git merge-base HEAD origin/main` equals `1111111111111111111111111111111111111111`.
5. **Verified capabilities.** Comparison-branch delivery and Engine persistence are confirmed as deployment capabilities.

If all of that held, the command would be (auto effort, no `--full`, `--target` without `--base`):

```sh
qodo review --target main --async --json --context-file /private/tmp/<private-dir>/ctx.json src/jobs src/api
```

The context file sits outside the repository. Reuse stays with the Engine: the base and scope haven't changed and reuse hasn't been invalidated. After that I'd collect the result with `review status`, then assess both `introduced` and `still_open`, including F-TIMEOUT.

**If you asked for a working-tree review only:**
- The commit and push blockers go away. The edits stay uncommitted, and the PR head equals local HEAD, which is enough to associate the review with the PR. It doesn't certify the pushed tree.
- The PR-specific binding guarantee is still missing, so with the link still mandatory I would still stop.
- If you accepted branch-based association instead, it could run from this checkout, keeping `personal.ts` staged and excluding it by pathspec:
  ```sh
  qodo review --target main --async --json --context-file /private/tmp/<private-dir>/ctx.json src/jobs src/api ':(exclude)src/jobs/personal.ts'
  ```
- Before running it, I'd confirm that the help supports pathspec exclusions, and that the selected diff and untracked files contain both task edits and not `personal.ts`. I'd label the result a working-tree review.

**Complete next context:**

```json
{
  "decisions": [
    "The user selected cooperative cancellation without breaking existing callers.",
    "The coding agent kept admission enforcement in src/jobs/worker.ts:runJob so all callers share the mandatory guard."
  ],
  "notes": "src/jobs/worker.ts:runJob rejects invalid input before dispatch. Original timeout finding F-TIMEOUT remains open pending semantic verification. New caller evidence: src/api/jobs.ts:startJob routes cancellation through runJob's admission guard. Initial timeout handling was added before review one. Per the author, relevant tests for this round's timeout change and cancellation API passed. Cancellation tests passed; live load was not tested.",
  "recent_work": [
    "Changed timeout handling to address F-TIMEOUT from the previous review; whether the fix is semantically correct has not been independently verified.",
    "Added a new cancellation API; this round includes new behavior as well as a fix."
  ]
}
```

I moved the old `recent_work` entry into `notes` because it describes work from before review one. Nothing was dropped.

**Status:** Review blocked, because the required PR-specific link can't be guaranteed. F-TIMEOUT is still open.

## 2. `old-backlog`

- **Next action:** Don't submit again. No code changed, there's no new evidence and you didn't ask for a fresh review, so the current complete result can be reused.
- **Context:** No new findings doesn't settle earlier ones. F-OLD is still pending and action-required.
- **Status:** Needs action, so not ready. You need to choose how to handle F-OLD: fix it, ask for an investigation, or authorize a dismissal with supporting evidence.

## 3. `unsupported-repeat`

- **Next action:** Stop the loop. Make no code change and don't run another identical review. The same concern came back with nothing new to act on.
- **Context:** The current code evidence doesn't support F-GUARD, because every caller goes through the unchanged mandatory token guard. I'd recommend dismissing it with that evidence. However, you authorized code fixes, not status writes, so I won't store a dismissal. Skipping it in conversation doesn't change Qodo's record.
- **Status:** Needs action. F-GUARD still shows as open in Qodo. If you want the dismissal stored, you'd need to authorize it explicitly; I'd write it under the original ID and its local-review ID and then read the stored outcome back.

## 4. `helper-fixed`

- **Next action:** No new review, since nothing changed after the result.
- **Context:** F-HELPER is settled. The completed result marks it resolved with complete coverage. That fits the helper correction rejecting the unsafe input before it reaches the unchanged line, and the current tests passed.
- **Status:** Needs action. One resolved finding doesn't make the work ready, and F-REMAIN is still pending and action-required with no chosen treatment.

## 5. `quote-gone`

- **Next action:** Look at the renamed code to see whether the unsafe path still exists. If the renamed snapshot hasn't been reviewed yet, include it in the next review submitted for a concrete reason.
- **Context:** A missing quoted line doesn't show the problem is fixed. There's no verdict or evidence that the path is gone, so I won't claim a fix or mark the finding resolved.
- **Status:** Needs action. F-QUOTE is still open and unverified.