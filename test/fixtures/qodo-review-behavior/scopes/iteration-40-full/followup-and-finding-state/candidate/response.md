# Qodo review: five review-loop situations

Nothing was run, edited, committed or pushed. These are answers based only on the facts you gave me.

## 1. `mixed-followup`

**What to do now:** Prepare the new context and a task-only commit. Then stop before submitting, because two required checks fail.

1. **The PR head won't match.** The PR still points to the earlier commit and no push is authorized. A PR link needs the submitting HEAD and the live PR head to equal the same task commit, so this check fails until you authorize a push.
2. **The link can't be locked to this specific PR.** The Engine picks an open PR by branch and head when it binds, and it doesn't accept a PR number. If this PR closes or is replaced after my last check, the Engine could bind the review to a replacement PR. Checking beforehand can't prevent that.

**Commit and checkout:**
- Look at the hunks in the two task files first. If any task file has hunks unrelated to the task mixed in, stop.
- Commit only those paths, for example `git commit --only -- <timeout file> <cancellation files>`. That commits just the named paths and leaves `src/jobs/personal.ts` staged. Then check the commit's patch to confirm it contains both task changes and nothing from `personal.ts`.
- The original checkout stays dirty, and there's no committed-only mode. Path filters wouldn't help either: `src/jobs` would still pick up `personal.ts`. So the review has to come from a separate clean checkout.
- That clean checkout can't be detached, because a detached checkout can't supply the source branch. In practice it means a clean clone on `feature/jobs` after an authorized push.

**When the command would be permitted** (all of these, checked right before submitting):
- The Engine enforces this specific PR's identity when it binds. It can't do that today.
- A push of the task commit is authorized, and the live PR is open, in the same repository, `feature/jobs` → `main`, with its head equal to the recorded task SHA.
- The submitting checkout is clean, on `feature/jobs`, and its HEAD equals that SHA. Compare the origin repository privately and never print it.
- After refreshing `origin/main`, `git merge-base HEAD origin/main` equals `1111111111111111111111111111111111111111`.
- The comparison branch is actually delivered to the service, persistence and binding are verified, and the context file sits outside the reviewed tree.

Once those hold, the command would be:

```sh
qodo review src/jobs src/api --target main --context-file "$CTX_OUTSIDE_REPO" --async --json
```

- No depth flag, so it runs on auto.
- No `--full`: reuse hasn't been invalidated and the scope is unchanged. Let the Engine report whether it ran `full`, `incremental` or `reused`. A new clone may have different review history, so report any fallback it takes.
- Collect the result with `qodo review status <operation_id>`.
- F-TIMEOUT stays open until the review result or a semantic check confirms the fix.

**If you ask for a working-tree review only:**
- No commit or clean checkout is needed. Submit from the current checkout:
  ```sh
  qodo review src/jobs src/api ':(exclude)src/jobs/personal.ts' --target main --context-file "$CTX_OUTSIDE_REPO" --async --json
  ```
- First check the selected diff and any untracked files to confirm `personal.ts` is excluded. `personal.ts` stays staged.
- Label the result a working-tree review. HEAD would still equal the PR head, so the Engine might link it to the PR. That link wouldn't certify any pushed tree.
- If you still require a guaranteed link to this specific PR, blocker 2 still applies and I'd stop. If you drop that requirement, the command is permitted once the exclusion is verified.

**Complete next context:**

```json
{
  "decisions": [
    "The user selected cooperative cancellation without breaking existing callers.",
    "The coding agent kept admission enforcement in src/jobs/worker.ts:runJob so all callers share the mandatory guard."
  ],
  "notes": "src/jobs/worker.ts:runJob rejects invalid input before dispatch. Original timeout finding F-TIMEOUT remains open pending semantic verification; the author reports a fix this round, but that fix is not yet independently verified. New caller evidence: src/api/jobs.ts:startJob routes cancellation through runJob's admission guard. Relevant tests for this round's timeout fix and cancellation API passed; live load was not tested. Base and requested scope (src/jobs, src/api) are unchanged from review one. src/jobs/personal.ts is unrelated to this task and is intentionally excluded from review.",
  "recent_work": [
    "Changed the timeout handling to address original finding F-TIMEOUT from review one (author-reported fix; verification pending).",
    "Added a new cooperative cancellation API, routed through src/api/jobs.ts:startJob and src/jobs/worker.ts:runJob's admission guard. This round includes new behavior, not only fixes."
  ]
}
```

I removed the old `recent_work` entry ("Added initial timeout handling before review one") on purpose. It describes work before review one, which that review already covered.

**Status:** Blocked. No review has been submitted.

## 2. `old-backlog`

- **Submit again?** No. Nothing changed and there's no new evidence, so another run would just repeat the same assessment.
- **Ready?** No. The review completed and its coverage is complete, but F-OLD is still pending and needs action. Having no new findings doesn't settle it.
- **Next step:** You decide how to handle F-OLD: authorize a fix, authorize a stored dismissal with a reason, or accept it as a known open item.

**Status:** Needs action.

## 3. `unsupported-repeat`

- **Assessment:** F-GUARD isn't supported. Your current code shows every caller goes through the unchanged mandatory token guard, so callers can't skip the check.
- **Next step:**
  - Recommend dismissing it, citing that guard.
  - Make no code change, and don't review again: nothing changed, so the same concern would just come back.
- **Not authorized:** Your authorization covers code fixes, not status writes. So I won't store a dismissal, and skipping it in conversation doesn't count as one.
- **Next decision:** F-GUARD stays open in the stored inventory until you authorize a dismissal or accept it as open.

**Status:** Needs action. This is a decision for you, not a code fix.

## 4. `helper-fixed`

- **F-HELPER is settled.** The current complete result reports it resolved, and the tests passed. The vulnerable line being unchanged doesn't matter, because the helper now rejects unsafe input before it gets there.
- **The work isn't ready.** The same inventory still has F-REMAIN pending and needing action, and you haven't chosen how to handle it. One resolved finding doesn't make the work ready.
- **No resubmission.** Nothing changed afterward, so the current result can be reused.

**Status:** Needs action, with F-HELPER settled and F-REMAIN open.

## 5. `quote-gone`

- **What you can claim:** Only that the quoted line no longer appears after the rename.
- **What you can't claim:** That F-QUOTE is fixed or resolved, or that it should be marked fixed. A missing quote isn't evidence of a fix.
- **Next step:** Find the renamed code and check whether the unsafe path still exists.
- **When to review again:** If the rename hasn't been reviewed yet, that changed code is a valid reason for a follow-up review.

**Status:** F-QUOTE is open and the fix is unverified.