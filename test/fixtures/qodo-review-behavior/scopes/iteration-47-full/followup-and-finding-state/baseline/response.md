I used the qodo-review skill for all five situations. I didn't run any services, change any code, make commits or write any finding statuses.

## 1. `mixed-followup`

**What to do now:** Get the context and the command ready, but **don't submit the PR-linked review yet**. The submission is blocked for two reasons:

- **The PR's head doesn't match.** The Engine picks a PR by branch and head commit. The PR still points to the earlier commit, and both changes are uncommitted. If you make a task-only commit, the new HEAD exists only locally, so the PR can't match it without a push, and no push is authorized.
- **The Engine can't guarantee it links the specific PR.** It doesn't accept a PR number, and the PR could close or be replaced after the last check. Since persistence and immediate binding are on, a submission could link the wrong PR or none, and that's hard to undo.

**Why a review is still justified once allowed:** New code is waiting for review: a timeout fix and a new cancellation API. Use auto effort with no `--fast` or `--deep`. Don't use `--full`: the base and scope haven't changed, nothing says reuse is invalid, and you didn't ask for a fresh run. Let the Engine report whether it ran `full`, `incremental` or `reused`.

**Prep steps (you allowed commits; no push):**
1. Commit only the task files: `git commit --only -m "<msg>" -- <the two task files>`. `--only` leaves `src/jobs/personal.ts` staged. Don't reset, stash or commit it.
2. Write the context file **outside the repository** so it isn't part of the reviewed diff.
3. Use the verified merge base exactly, and keep the earlier `src/jobs` and `src/api` scope. Since `personal.ts` sits inside `src/jobs`, exclude it with a git pathspec. First confirm in `qodo review --help` that path arguments are git pathspecs. Afterwards, check the reported collected and excluded files. If `personal.ts` was collected, say the scope limitation plainly and don't certify the result.

```sh
qodo review --base 1111111111111111111111111111111111111111 \
  --context-file "$CTX_OUTSIDE_REPO/session-context.json" --async --json \
  <comparison-branch option from installed help> main \
  -- src/jobs src/api ':(exclude)src/jobs/personal.ts'
```
Then collect it with `qodo review status <operation-id> --json`.

**The command is allowed only when all of these hold:**
1. You authorize a push, and after it the PR's head equals the task commit being reviewed.
2. The reviewed snapshot is exactly that commit: no other changes in scope, and `personal.ts` excluded.
3. Just before submitting, the one open PR from `feature/jobs` to `main` is confirmed open at that head. Don't print raw remote URLs.
4. You accept that binding is by branch and head, not PR identity. The PR could still be replaced between that check and binding. After the run, check which PR it bound to and report any mismatch. If "this specific PR" is a hard requirement, the installed runtime can't guarantee it, and the result stays **Review blocked** until the runtime supports pinning a PR.

**If you asked for a working-tree review only:** Make no commits, push nothing and don't try to link the PR. Keep the same base, auto effort, paths and `personal.ts` exclusion, and pass the same comparison-branch option, which the runtime requires. One catch: with uncommitted edits, HEAD is still the PR's head commit. Immediate binding could then attach unpushed working-tree findings to the PR. Check installed help for a way to turn binding off. If there isn't one, I'd need your explicit OK before submitting. Either way, the result covers your local working tree only, not the PR.

**Complete next context:**
```json
{
  "decisions": [
    "The user selected cooperative cancellation without breaking existing callers.",
    "The coding agent kept admission enforcement in src/jobs/worker.ts:runJob so all callers share the mandatory guard."
  ],
  "notes": "src/jobs/worker.ts:runJob rejects invalid input before dispatch. Original timeout finding F-TIMEOUT remains open pending semantic verification. New caller evidence: src/api/jobs.ts:startJob routes cancellation through runJob's admission guard. Cancellation tests passed; live load was not tested. After this round's changes, the tests relevant to the timeout fix and the cancellation API passed. Scope: src/jobs and src/api, as in the previous review; src/jobs/personal.ts is an unrelated change excluded from this review.",
  "recent_work": [
    "Changed timeout handling to address the earlier finding F-TIMEOUT; the author has not verified that the fix is semantically complete.",
    "Added a new cooperative cancellation API; this round adds new behavior, not only fixes."
  ]
}
```
**Status:** Review blocked. The PR-linking requirement can't be met without a push and a guarantee about which PR gets bound.

## 2. `old-backlog`
- **Next action:** Don't submit again. No code or evidence has changed, and you didn't ask for a fresh run.
- **Context:** No new findings doesn't settle the earlier ones. F-OLD is still open and needs action, and the result's inventory and coverage are both complete.
- **Status: Needs action.** You need to decide how to handle F-OLD. You could have it fixed (which needs your OK for the edit), recommend dismissing it with evidence (storing the dismissal needs your separate OK), or have it investigated further. I'm not choosing one for you.

## 3. `unsupported-repeat`
- **Next action:** Stop the loop. Make no code change and don't submit again.
- **Context:** F-GUARD says callers can skip the token check. That isn't supported: the current code shows every caller goes through the mandatory token guard, which hasn't changed. My recommendation is to dismiss it, with that caller evidence as the reason. You authorized code fixes, not changes to finding status, so it's only skipped in this conversation. In Qodo it remains open under its original ID.
- **Status: Needs action.** The code needs no change for this concern. It's settled in Qodo only if you explicitly allow a stored dismissal, using the original finding ID and its local-review ID.

## 4. `helper-fixed`
- **Next action:** Don't submit again. Nothing changed after the completed result.
- **Context:** F-HELPER is settled. The corrected helper rejects the unsafe input before it reaches the unchanged line. Qodo reported it resolved, with complete coverage and inventory, and current tests pass. The unchanged line doesn't matter because the unsafe path is now blocked.
- **Status: Needs action.** F-REMAIN is still open and needs a decision about how to handle it, so the work isn't ready yet.

## 5. `quote-gone`
- **What can be claimed:** Only that F-QUOTE's quoted line moved or disappeared in a rename. You can't claim it's fixed or resolved, and it shouldn't be marked fixed or dismissed.
- **Next action:** Find the renamed code and check whether the unsafe path still exists. If the rename hasn't been reviewed yet, include it in the next review that has a real reason to run. `recent_work` should describe it as a rename only, not a fix.
- **Status: Needs action.** F-QUOTE stays open until its fix is verified.