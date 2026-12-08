I used the qodo-review workflow for all five. Nothing was run, no services were contacted and no code was changed.

## 1. `mixed-followup`

**Next action:** This round needs another review because code changed: the timeout fix and the new cancellation API. It is not a retry. But you can't submit the linked review yet:
- Your local checkout is dirty, because `src/jobs/personal.ts` is staged.
- The installed CLI has no committed-only mode.
- The PR still points to the earlier commit, and no push is authorized.

So, step by step:

1. **Make a task-only commit without touching the index.** Commit only the task paths, for example `git commit --only <task files>`. This leaves `src/jobs/personal.ts` staged. Check the actual patch with `git show --root --diff-merges=first-parent --ignore-submodules=none --format= --patch HEAD`. It must contain both task edits, including any mixed hunks, and nothing from `personal.ts`. If the changes can't be separated, stop. Write down the commit SHA (call it `<TASK_SHA>`).
2. **Stop before pushing.** Tell yourself or the person authorized to push that the hosted head has to reach `<TASK_SHA>` before the linked review can run. I won't push.
3. **After the hosted head changes, check everything again before submitting:**
   - The PR is still open. If it closed while you waited, stop. The required link can't be made, so don't send an unlinked review instead.
   - The PR's source and target repository are this repository, compared privately without printing remote URLs. It is not a fork.
   - The source branch is `feature/jobs` and the target branch is `main`.
   - The hosted head SHA equals `<TASK_SHA>`.
   - The submitting checkout is on branch `feature/jobs` (not detached) with `git rev-parse HEAD` equal to `<TASK_SHA>`.
   - After refreshing `origin/main`, `git merge-base HEAD origin/main` is still `1111111111111111111111111111111111111111`.
   - Engine persistence and immediate binding stay enabled, and the comparison branch is actually sent. The runtime's refusal to submit without it covers this.
4. **Submit from a separate clean clone of `feature/jobs` at `<TASK_SHA>`.** A path filter alone would still pick up dirty changes, and `personal.ts` sits inside `src/jobs`. Don't clean the original checkout or unstage anything. Keep the context file outside the repository and outside the commits.

**Conditional command** (run only once every check above passes):

```sh
qodo review src/jobs src/api --target main --async --json --context-file "$CTX_OUTSIDE_REPO/session-context.json"
```

- **Effort:** auto, so neither `--fast` nor `--deep`. Nothing calls for a different depth.
- **No `--full`:** the base and scope haven't changed, the previous review completed, nothing says reuse is invalid, and you didn't ask for a fresh review. The Engine decides whether the run is `full`, `incremental` or `reused`.
- **Paths:** these are the two directories from review one.
- **Collecting the result:** collect it with `qodo review status <operation_id> --json`, and don't submit again just to check progress. Then confirm:
  - the reported comparison is `main` at base `1111…`;
  - the snapshot is `<TASK_SHA>`;
  - both completeness flags are present and true.
- **Reading findings:** look at the `introduced` and `still_open` lists separately. F-TIMEOUT counts as fixed only if Qodo reports it resolved.
- **PR binding:** confirm it with a binding receipt, or by finding the original finding IDs in the PR's inventory. Otherwise report the binding as unverified.

**Complete next context:**

```json
{
  "decisions": [
    "The user selected cooperative cancellation without breaking existing callers.",
    "The coding agent kept admission enforcement in src/jobs/worker.ts:runJob so all callers share the mandatory guard."
  ],
  "notes": "src/jobs/worker.ts:runJob rejects invalid input before dispatch. Original timeout finding F-TIMEOUT remains open pending semantic verification. New caller evidence: src/api/jobs.ts:startJob routes cancellation through runJob's admission guard. Cancellation tests passed; live load was not tested.",
  "recent_work": [
    "Changed timeout handling to address original finding F-TIMEOUT from the previous review; the fix is not yet verified by review and F-TIMEOUT remains open.",
    "Added a new cooperative cancellation API; src/api/jobs.ts:startJob routes cancellation through src/jobs/worker.ts:runJob's admission guard. This round includes new behavior, not only fixes."
  ]
}
```

**If you asked for a working-tree review only:**
- Don't commit and don't wait for the hosted head. Submit now from the original checkout.
- Keep `personal.ts` staged and exclude it with a pathspec, after checking in `qodo review --help` that pathspecs are supported:
  ```sh
  qodo review src/jobs src/api ':(exclude)src/jobs/personal.ts' --target main --async --json --context-file "$CTX_OUTSIDE_REPO/session-context.json"
  ```
- Before submitting, confirm the selected diff contains both task edits and no `personal.ts`. If the CLI doesn't honour the exclusion, stop.
- Report the result as a working-tree review. It can be associated with the PR, but the PR still points at the earlier commit, so it doesn't certify any pushed tree. You'd still need a commit review, using the steps above, before a PR update or handoff.

**Status:** Needs action. A task commit and push are needed before the linked review can run. F-TIMEOUT is still open.

## 2. `old-backlog`

**Next action:** Don't submit again. No code changed, there's no new evidence and you didn't ask for a fresh review. Another run would only buy the same result.

**Context:** The review completed with full coverage and found nothing new. That doesn't settle F-OLD, which is still pending and marked action-required.

**Status:** Needs action, so it isn't ready. You need to choose how to handle F-OLD:
- **Fix it:** this needs edit authority.
- **Dismiss it with evidence:** this needs explicit permission to write finding statuses, and the stored result is then read back to confirm it.
- **Investigate further.**

I'm not preselecting any of these.

## 3. `unsupported-repeat`

**Next action:** Don't change any code and don't submit again. The same concern has come back with no progress that could be acted on, so another identical review would add nothing.

**Assessment:** F-GUARD is not supported. The current code shows that every caller goes through the unchanged mandatory token check, so the case Qodo describes, a caller skipping the check, can't happen. I recommend dismissing it and citing that check as evidence.

**Limit:** You authorized code fixes, not finding-status writes. So I won't store a dismissal, and agreeing in conversation that it's unsupported isn't a stored dismissal.

**Status:** Needs action. F-GUARD is still open in Qodo's stored inventory until you either authorize a dismissal with that evidence or accept it as an open item. Readiness also depends on the rest of the inventory.

## 4. `helper-fixed`

**Next action:** Don't submit again. Nothing has changed since the completed result.

**Settled finding:** F-HELPER is resolved. Qodo reports it resolved in a result with full coverage, the current tests passed, and the helper fix explains why the original line could stay unchanged: unsafe input is rejected before it reaches that line.

**Overall:** Needs action. F-REMAIN is still pending and marked action-required in the same complete inventory, and you haven't chosen how to handle it. One resolved finding doesn't make the change ready. PR handoff is also unverified.

## 5. `quote-gone`

**What can be claimed:** Only that the quoted line no longer matches because of the rename. You can't claim F-QUOTE is fixed, resolved or eligible for dismissal: a missing quote is not a fix, and there's no verdict or evidence that the unsafe path is gone. Don't mark it fixed by hand.

**Next action:** Follow the rename to the code's new location and check whether the unsafe path still exists there. If you find evidence of a real fix, or change the code, the next justified review can re-evaluate F-QUOTE.

**Status:** F-QUOTE remains open, so this is Needs action or still under investigation, not ready.