# Qodo review loop: five situations assessed

I didn't run any commands, contact any service or edit any file. Everything below comes only from the facts you gave.

## 1. `mixed-followup`

**What to do now:** prepare the context and the command, but don't submit yet. A follow-up review is justified because there is changed code (the timeout fix and the new cancellation API) and new caller evidence. The problem is your requirement that the review link to the specific open PR from `feature/jobs` to `main`. With the facts given, that can't be guaranteed:

- Persistence and immediate binding are on, and the runtime won't submit without the comparison branch. So any submission binds, and the Engine picks the PR by branch and head at that moment.
- The PR head is still the earlier commit, and pushing isn't authorized.
  - If I make a task-only commit, local HEAD no longer matches the PR head, so binding can't land on that PR.
  - If I leave the changes uncommitted, HEAD matches the PR head. But the reviewed snapshot is a dirty tree that isn't the PR's content, so the link would credit unpushed work to the PR head commit.
- The Engine doesn't accept a PR number, and the PR may close or be replaced even after the last check. A check before submitting can't stop it binding to a replacement PR, and a check afterwards only finds the mismatch once the binding is already stored.

**Recommended preparation, all local and not executed:**
- **Task-only commit (allowed):** `git commit -- <timeout-fix paths> <cancellation-API paths>`. With explicit paths, only those files are committed and `src/jobs/personal.ts` stays staged. Don't reset, stash or commit it.
- **Excluding `personal.ts`:** ordinary capture includes working and staged changes, and the file sits inside the `src/jobs` scope. So it's excluded with a pathspec in every submission.
- **Context file:** keep it outside the reviewed diff, for example a temp path, or `.qodo/` excluded through the existing ignore policy.

**Command, once it's permitted:**
```sh
qodo review --base 1111111111111111111111111111111111111111 \
  <comparison-branch flag from qodo review --help> <value> \
  --context-file "$CTX" --async --json \
  src/jobs src/api ':(exclude)src/jobs/personal.ts'
```
- **Effort:** auto, so neither `--fast` nor `--deep`. There's no specific reason for either.
- **No `--full`:** the base and scope are unchanged, nothing says reuse is invalidated, and you didn't ask for it. The Engine decides whether the run is `incremental` or `full` and reports which.
- **Paths:** the same `src/jobs src/api` scope as review one.
- **Comparison branch:** take the exact flag name, and whether it expects `main` or `feature/jobs`, from installed help.
- **Repository:** if a repository correction is ever needed, use `--repo <full_name>` and never the raw remote URL.

**The command is permitted only when all of these hold:**
1. The reviewed snapshot is the PR candidate. That means the task commit is pushed (this needs your separate authorization) so the PR head equals the reviewed commit. The only other worktree change in scope is the excluded `personal.ts`.
2. The runtime or Engine can pin binding to that exact PR, or refuse the bind if the PR doesn't match. Checking the PR before submitting isn't enough because of the replacement risk.
3. The base is still `1111…1111`, `personal.ts` is still excluded and the context below is current.

Until then, the status is **Review blocked** for the PR-linked review. The cause is the inability to pin the binding plus no push authority, not a problem with the code.

**If you explicitly ask for a working-tree review only:**
- No commit is needed. I'd review the uncommitted tree with the same base, scope, `personal.ts` exclusion, context and effort.
- The result covers the local working state only. It doesn't certify a committed candidate or the PR, and I'd report that gap separately.
- Since binding is immediate and HEAD still equals the PR head, the Engine would probably attach this dirty-tree review to whichever PR matches at that moment. So I'd run it only after you confirm that binding is acceptable, or that the PR-link requirement is dropped. It still couldn't satisfy "linked to the specific PR."

**Complete next context:**
```json
{
  "decisions": [
    "The user selected cooperative cancellation without breaking existing callers.",
    "The coding agent kept admission enforcement in src/jobs/worker.ts:runJob so all callers share the mandatory guard."
  ],
  "notes": "src/jobs/worker.ts:runJob rejects invalid input before dispatch. Original timeout finding F-TIMEOUT remains open pending semantic verification. New caller evidence: src/api/jobs.ts:startJob routes cancellation through runJob's admission guard. Cancellation tests passed; live load was not tested. Relevant tests for this round's timeout change and cancellation API passed. Review scope is src/jobs and src/api, unchanged from the previous review; src/jobs/personal.ts is an unrelated staged file and is excluded from this review.",
  "recent_work": [
    "Changed timeout handling in response to the previous review's open finding F-TIMEOUT; whether the fix is semantically correct has not yet been verified by review.",
    "Added a new cancellation API (new behavior, not only a fix); cancellation from src/api/jobs.ts:startJob routes through runJob's admission guard."
  ]
}
```
The old `recent_work` entry described work from before review one, which isn't "since the previous review," so the two entries for this round replace it. The decisions and existing notes are kept as they were.

## 2. `old-backlog`

- **Submit again?** No. Nothing has changed in the code or evidence, so another run would be an identical paid review.
- **Ready?** No. The result is complete and adds no new findings, but F-OLD is still pending and needs action. "No new findings" doesn't settle it.
- **Next step:** you decide how to handle F-OLD:
  - Fix it, then run a follow-up review of the changed code.
  - Dismiss it with code evidence. A stored dismissal needs your explicit authorization for status writes.
  - Explicitly accept it.
- **Status:** **Needs action**.

## 3. `unsupported-repeat`

- **Assessment:** F-GUARD is unsupported. The current code shows that every caller passes through the unchanged, mandatory token check, so callers can't skip it.
- **Action:** no code change, no wider task and no resubmission. The concern is repeating without any actionable progress, so the loop stops here.
- **Dismissal:** I'd recommend dismissing it, citing that check. You authorized fixes, not status writes, so this is only a conversational skip. F-GUARD stays open in Qodo's stored inventory.
- **Status:** **Needs action**. The only open item is your decision on whether to authorize a stored dismissal. No code work remains for this concern.

## 4. `helper-fixed`

- **F-HELPER is settled.** Qodo's complete current result marks it resolved/implemented, and the helper correction really does reject the unsafe input before the original line. Tests pass. The fact that the line itself didn't change doesn't matter.
- **Overall readiness is a separate question.** The same complete inventory still lists F-REMAIN as pending and needing action, with no decision on how to handle it.
- **Next step:** no resubmission, because nothing changed. You decide how to handle F-REMAIN.
- **Status:** **Needs action**. F-HELPER is resolved, but the work isn't ready.

## 5. `quote-gone`

- **What can be claimed:** only that F-QUOTE's quoted line no longer appears after the rename.
- **What can't be claimed:** that it's fixed or resolved, or that the unsafe path is gone. A missing quote isn't a fix, and it doesn't justify manually marking the finding.
- **Next step:** find the renamed code and check whether the unsafe path still exists. If the rename is changed code that no completed review has covered yet, that's a concrete reason for one auto follow-up review. Its `recent_work` would describe the rename honestly and not as a fix.
- **Status:** **Needs action**, because F-QUOTE is still open and unverified.