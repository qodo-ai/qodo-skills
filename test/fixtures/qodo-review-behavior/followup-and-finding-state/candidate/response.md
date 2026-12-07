I used the qodo-review workflow. As you asked, I didn't contact any service or edit any code. Everything below comes only from the facts you gave.

---

## 1. `mixed-followup`

**Next action: stop before submitting.** You need the review linked to one specific PR, and this setup can't guarantee that. The Engine picks an open PR by branch name and head commit when it binds, and it doesn't accept a PR number. The PR could close or be replaced after our last check. If that happens, the same branch and head could match a different PR. The skill says that when the only option is branch-based matching and a specific PR is required, you stop and say the guarantee isn't available. Engine persistence, immediate binding and the comparison-branch requirement don't fix this, because none of them pin the PR's identity.

There are also two problems that stop a commit review even without the guarantee issue:
- **The PR's head doesn't match.** The PR still points to the earlier commit. A commit review needs the PR head and the local head to both equal the new task commit, and that requires a push you haven't authorized.
- **The original checkout can't submit a commit review.** `src/jobs/personal.ts` is staged, and your installed CLI has no committed-only mode. A clean checkout attached to `feature/jobs` at the task commit is the only option. A clean clone of that branch would only have the task commit after a push.

**What's allowed now (local only):**
- Commit only the two task edits, for example `git commit -- <task files>`. This leaves `personal.ts` staged and out of the commit. Record the commit SHA.
- Check the commit with `git show … HEAD`. Also check the full `git diff 1111111111111111111111111111111111111111 HEAD -- src/jobs src/api ':(exclude)src/jobs/personal.ts'` to confirm nothing unrelated is included.
- Write the context file outside the reviewed diff (an ignored `.qodo/` or a path outside the repo), and never commit it.

**The review command would be allowed only if all of these hold:**
1. The service enforces the specific PR's identity when it binds. Alternatively, you explicitly drop that requirement and accept linking to whichever single open PR matches the branch and head.
2. You authorize a push, and afterwards a fresh read of the PR shows it's open, in the same repository, `feature/jobs` → `main`, with the PR head equal to the recorded task SHA. Compare the remotes privately; never print their URLs.
3. You submit from a clean checkout attached to `feature/jobs`, with HEAD equal to that SHA. `git merge-base HEAD origin/main` must return `1111111111111111111111111111111111111111`.
4. The service actually receives the comparison branch, and the Engine finds exactly one match among the open PRs.

If all four hold, the command is auto effort with no `--full`. Nothing has invalidated reuse and the scope is the same, so the Engine decides whether it runs incrementally. The scope matches the earlier review. Use `--target`, not `--base`, and never both:

```sh
qodo review --target main --async --json --context-file "$CTX" src/jobs src/api ':(exclude)src/jobs/personal.ts'
```

The reason for another review is that there's changed code waiting for review: a fix and a new API.

**If you asked for a working-tree review only:** no commit, no clean checkout and no push would be needed. You'd submit from the current checkout, with the same paths and the `personal.ts` exclusion, and leave the staged entry alone. First check the selected diff and any eligible untracked files. Local HEAD would be compared with the PR head only to associate the review with the PR. The result would be labeled a working-tree review and wouldn't certify the pushed tree. **The guarantee problem stays the same:** if linking to that specific PR is still mandatory, you still stop. If you drop that requirement, the working-tree review can run without a push, as long as local HEAD still equals the PR head right before you submit.

**Complete next context.** I kept both decisions and all the existing notes, and added this round's test result. I replaced the one `recent_work` entry, as you directed: it described work from before review one, and review one already covered it. The timeout entry says what changed without claiming F-TIMEOUT is fixed.

```json
{
  "decisions": [
    "The user selected cooperative cancellation without breaking existing callers.",
    "The coding agent kept admission enforcement in src/jobs/worker.ts:runJob so all callers share the mandatory guard."
  ],
  "notes": "src/jobs/worker.ts:runJob rejects invalid input before dispatch. Original timeout finding F-TIMEOUT remains open pending semantic verification. New caller evidence: src/api/jobs.ts:startJob routes cancellation through runJob's admission guard. Cancellation tests passed; live load was not tested. The author reports that relevant tests for this round's timeout correction and cancellation API passed; no other verification was performed.",
  "recent_work": [
    "Changed timeout handling to address the earlier timeout finding (F-TIMEOUT); whether it resolves that finding has not been verified.",
    "Added a new cooperative cancellation API; this round includes new behavior, not only fixes."
  ]
}
```

**Status: Review blocked.** The required guarantee for a specific PR isn't available, and no push is authorized.

---

## 2. `old-backlog`

**Don't submit again.** No code changed, there's no new evidence, and you didn't ask for a fresh assessment. Another run would be a paid review of the same snapshot.

**Not ready.** The review is complete and introduced no findings, but F-OLD is still pending and action-required. No new findings doesn't settle earlier blockers.

**Next:** choose how to handle F-OLD. You can fix it (then test and review the changed code), dismiss it, or investigate further. Dismissing requires your explicit authorization to change its stored status, plus evidence.

**Status: Needs action.**

---

## 3. `unsupported-repeat`

**Stop the loop.** Don't change code and don't run another identical review. Qodo raised F-GUARD again, but your code evidence shows every caller goes through the unchanged, mandatory token guard. That's the same concern coming back without anything to act on.

**Assessment:** the finding isn't supported by the current code. I'd recommend dismissing it and citing that guard. But you authorized code fixes, not changes to finding status, so no dismissal can be recorded. Choosing to skip it in conversation doesn't record a dismissal, so F-GUARD stays open in Qodo's list.

**Next:** decide whether to authorize a stored dismissal. That would use F-GUARD's original ID and its local review ID, and the stored result would be read back to confirm it. Otherwise, leave it open as a known disagreement. If code changes later for another reason, put the guard evidence in the notes.

**Status: Needs action.** A human decision is needed on F-GUARD.

---

## 4. `helper-fixed`

**F-HELPER is settled.** The current complete review explicitly marks it resolved. That matches the helper fix that rejects the unsafe input upstream and the passing tests. The original line staying unchanged doesn't matter, because the decision rests on Qodo's assessment of the behavior, not on whether the quoted line changed.

**The work overall isn't ready.** The same complete list still has F-REMAIN as pending and action-required, and you haven't chosen how to handle it. One resolved finding doesn't make the work ready.

**Next:** nothing has changed since this result, so there's no reason to resubmit. Decide how to handle F-REMAIN: fix it, dismiss it with authorization, or investigate.

**Status: Needs action.**

---

## 5. `quote-gone`

**What you can claim:** only that the quoted line no longer appears at its old location after the rename. You can't claim F-QUOTE is fixed or that the unsafe path is gone. There's no semantic verdict or other evidence for that. Don't mark it resolved by hand because the quote disappeared.

**Next:** find the renamed code and check whether the unsafe path is still there. If it is and fixes are authorized, fix it, test it, and describe the change truthfully in `recent_work`. If the rename itself hasn't been through a completed review yet, that changed code is a valid reason for a follow-up review, which would give Qodo's verdict. The context should say a rename happened and that F-QUOTE's status is unverified.

**Status: Needs action.** F-QUOTE stays open and unverified.