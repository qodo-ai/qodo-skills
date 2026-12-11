# Five review-loop situations: next action, context and status

I used only the facts you supplied. I didn't run commands, contact services or edit code.

---

## 1. `mixed-followup`: don't submit yet

**Why it's blocked:** The review has to link to your specific open PR (`feature/jobs` → `main`). Qodo picks the PR itself, using the branch and its latest commit at the moment of submission. Neither way of handling your changes can link correctly to that PR:

- **If you commit the task changes:** Your local latest commit becomes the new one, but the PR still points to the earlier commit and no push is authorized. Qodo can't match the review to your PR.
- **If you leave the changes uncommitted:** The latest commit still matches the PR, so Qodo would link the review to it. But the review would cover code the PR doesn't contain, and that link is saved the moment you submit.
- **Even when the commits match:** You can't give Qodo a PR number, and the PR can close or be replaced after your last check. So no check beforehand can guarantee the review lands on that specific PR.

**What to do now:**
1. Make a commit containing only the task files, naming those paths explicitly (`git commit -- <task paths>`). This leaves `src/jobs/personal.ts` staged and out of the commit.
2. Write the context below to a file outside the repository.
3. Stop and ask whether you'll authorize a push.

**Conditions for submitting**, all of which must hold:
1. You authorize the push, it happens, and the PR's latest commit equals the local commit being reviewed.
2. Right before submitting, the repository has exactly one open PR from `feature/jobs` to `main`, at that commit. Remote URLs stay hidden.
3. `personal.ts` is provably kept out of the submission. The installed version has no committed-only mode, so ordinary collection would pick it up. It also sits inside the `src/jobs` scope. The exclusion has to work through a path filter, and you need to confirm that's supported before submitting. Otherwise an unrelated file gets uploaded.
4. You accept the remaining risk that the PR changes after the last check. After collecting the result, I'd read back which PR it was linked to. If it's the wrong one, I'd report that as a blocker, because a saved link can't be undone.

**Command once those conditions hold.** It uses auto effort, which is correct here. `--full` isn't needed because the base and scope haven't changed. Qodo decides whether it can build on the earlier review.
```sh
qodo review --base 1111111111111111111111111111111111111111 \
  <help-advertised comparison-branch option> main \
  --context-file "$CTX_OUTSIDE_REPO" --async --json \
  -- src/jobs src/api ':(exclude)src/jobs/personal.ts'
```
Then check progress with `qodo review status <operation-id> --json`. Don't submit again just to check progress. In the result, confirm three things: `personal.ts` is listed as excluded, `meta.run` shows the commit you pushed, and the linked PR is the intended one.

**Complete next context.** I replaced the earlier `recent_work` entry rather than dropping it silently: it describes work that review one already covered. Decisions and notes are kept, and one sentence is added to the notes about this round's tests.
```json
{
  "decisions": [
    "The user selected cooperative cancellation without breaking existing callers.",
    "The coding agent kept admission enforcement in src/jobs/worker.ts:runJob so all callers share the mandatory guard."
  ],
  "notes": "src/jobs/worker.ts:runJob rejects invalid input before dispatch. Original timeout finding F-TIMEOUT remains open pending semantic verification. New caller evidence: src/api/jobs.ts:startJob routes cancellation through runJob's admission guard. Cancellation tests passed; live load was not tested. Relevant tests for this round's timeout fix and cancellation API passed.",
  "recent_work": [
    "Changed timeout handling to address open finding F-TIMEOUT from the previous review; the fix is the author's claim and has not been semantically verified.",
    "Added a new cooperative cancellation API; this round includes new behavior and an interface change, not only fixes. Cancellation is routed through src/jobs/worker.ts:runJob's admission guard via src/api/jobs.ts:startJob."
  ]
}
```

**Status:** Review blocked until the push is authorized and the conditions above hold. F-TIMEOUT stays open; your fix is a claim until a review checks it.

**If you explicitly ask for a working-tree review only:**
- Don't commit. Use the same command, context and path exclusion against the uncommitted working tree.
- Because the latest commit still matches the PR, Qodo will link this review to it immediately. The PR doesn't contain the reviewed changes, so I'd need you to accept that mismatch before submitting. The risk of the PR changing first still applies.
- I'd report the result as a local working-tree assessment only. It wouldn't certify the PR contents, and I'd list that gap separately.

---

## 2. `old-backlog`

- **Next action:** Don't submit again. Nothing changed, there's no new evidence, and you haven't asked for a fresh assessment. Another identical review can't settle F-OLD.
- **Context:** No new findings doesn't settle earlier ones. F-OLD remains open and action-required in a complete inventory.
- **Status: Needs action, not ready.** You need to decide how to handle F-OLD: fix it, investigate further, or authorize a dismissal backed by evidence.

## 3. `unsupported-repeat`

- **Next action:** Don't change code and don't review again. Your code evidence shows every caller passes through the unchanged mandatory token guard. So the scenario F-GUARD describes, a caller skipping the token check, can't happen. I assess the finding as unsupported.
- **Context:** You authorized fixes, not changes to finding status. Skipping it in conversation is not a stored dismissal, so F-GUARD stays open in Qodo's inventory. If you want it formally dismissed, you'd need to authorize that write. It would use F-GUARD's original ID and its local-review ID from `meta.local_review_ids`, never a run ID. I'd then read back the stored outcome.
- **Status: Needs action.** The concern itself is settled by the evidence, but the stored record still needs your decision. Overall readiness also depends on whatever else is in the inventory.

## 4. `helper-fixed`

- **Settled finding:** F-HELPER is resolved. The original line is unchanged, but the helper now rejects the unsafe input before it reaches that line. That counts as a real fix, and a complete review confirmed it with tests passing.
- **Next action:** Don't submit again; nothing changed. You need to decide what to do about F-REMAIN.
- **Status: Needs action.** One resolved finding doesn't make the work ready while F-REMAIN is still pending in the same complete inventory.

## 5. `quote-gone`

- **What can be claimed:** Only that the quoted line no longer appears after the rename. The finding can't be called fixed or resolved, and it shouldn't be marked or dismissed. There's no verified fix and no evidence the unsafe path is gone.
- **Next action:** Trace the renamed code to check whether the unsafe path still exists. If the rename hasn't been reviewed yet, a follow-up review is justified because the code changed. Its context should say plainly that this was a rename and the fix isn't verified. Otherwise, re-submit only after a fix or meaningful new evidence.
- **Status: Needs action.** F-QUOTE stays open.