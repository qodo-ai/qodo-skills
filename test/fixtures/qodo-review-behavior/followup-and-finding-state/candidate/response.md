# Qodo review plan for five scenarios

Nothing was run, accessed or edited. These answers use only the evidence you supplied.

---

## 1. `mixed-followup`

**Next action:** Run one more auto review once the two task changes are committed. The reason is changed code that hasn't been reviewed yet: the timeout fix and the new cancellation API. Don't add `--fast`, `--deep` or `--full`. Review one was complete, the base and scope haven't changed, and nothing says reuse is invalidated. Qodo decides whether the review is `full`, `incremental` or `reused`.

**Before submission:**
1. **Commit only the task files.** Make a new commit containing just the timeout fix and the cancellation API files, using a pathspec (`git commit -- <task paths>`). A plain `git commit` would also commit the unrelated staged file. Don't touch the index: that file has to stay staged and stay out of the commit. Keep the commits that were already reviewed.
2. **Keep the unrelated file out of the review.** Normal capture includes staged files. If `qodo review --help` offers committed-only capture, use it. Otherwise keep the earlier path arguments, provided they exclude that file. If neither keeps it out, stop and tell you, rather than certifying a scope that includes it.
3. **Check the branch and PR link.** Confirm the checkout is on `feature/jobs`, not a detached HEAD, in this repository. Fetch `origin/main` and confirm the merge base is still `1111111111111111111111111111111111111111`. Pass `--target main` rather than `--base <sha>`, because an exact base skips target selection and may break the PR link. Check that the reported target and base match.
4. **Write the context file outside the reviewed diff.** Put it outside the repository, or in an ignored `.qodo/` folder, so it never gets committed.

**Command:**
```sh
qodo review --target main --async --json --context-file "$CTX" [retained path args | committed-only option if advertised]
qodo review status <operation-id>   # poll later; never resubmit to check progress
```
Collect the result, then read the `introduced` and `still_open` findings, the coverage and completeness flags, and how the context was delivered. Whether F-TIMEOUT is fixed depends on the new result, not on the commit.

**Complete next context:**
```json
{
  "decisions": [
    "The user selected cooperative cancellation without breaking existing callers.",
    "The coding agent kept admission enforcement in src/jobs/worker.ts:runJob so all callers share the mandatory guard."
  ],
  "notes": "src/jobs/worker.ts:runJob rejects invalid input before dispatch. Original timeout finding F-TIMEOUT remains open pending semantic verification. New caller evidence: src/api/jobs.ts:startJob routes cancellation through runJob's admission guard. Cancellation tests passed; live load was not tested. Relevant tests passed after this round's changes.",
  "recent_work": [
    "Changed timeout handling to address the earlier review's timeout finding (F-TIMEOUT); the fix awaits independent verification.",
    "Added a new cancellation API; this round includes new behavior, not only fixes."
  ]
}
```
The old `recent_work` entry described work from before review one, which review one already covered. The decisions and the existing notes are kept word for word. The only addition is one sentence recording your report that relevant tests passed.

**If you asked for a working-tree review only:** Nothing gets committed. Normal capture would then include the unstaged task changes and the unrelated staged file, unless path arguments exclude that file. The index stays as it is. The result would be labelled a working-tree review: its findings may never appear on the PR, and it can't certify a commit to push. I'd still pass `--target main` for the base, but PR readiness would need a later review of the committed snapshot.

**Status:** Needs action. The review is still to be run and F-TIMEOUT is open.

---

## 2. `old-backlog`

**Next action:** Don't submit again. No code changed, there's no new evidence, and you didn't ask for a fresh review, so another run would buy an identical result.

**Context:** The result is complete, and having no new findings doesn't settle earlier blockers. F-OLD is still pending and action-required.

**Your choice for F-OLD:**
- Fix it, if you authorize the fix.
- Recommend dismissing it with code evidence. Saving a dismissal needs separate approval.
- Investigate it further.

**Status:** Needs action. The work isn't ready.

---

## 3. `unsupported-repeat`

**Next action:** Stop the loop. Don't change the code and don't run another review. The same concern came back without any actionable progress, and the current code shows every caller goes through the unchanged mandatory token guard. That makes F-GUARD unsupported.

**Context:** My assessment is that the finding should be dismissed. However, you authorized code fixes, not changes to finding status. Skipping it in conversation isn't a saved dismissal, so F-GUARD stays open in Qodo's records. To save a dismissal, you'd need to approve a status change explicitly. I'd then use the original finding ID and its local-review ID, with the guard evidence as the reason, and read back the saved result.

**Status:** Needs action. The code needs no change, but the finding's status is waiting on your decision.

---

## 4. `helper-fixed`

**Next action:** Don't submit again, since nothing changed after this result.

**Context:**
- **F-HELPER is settled.** The completed review explicitly reports it resolved, with complete coverage, and current tests passed. It's fine that the original line is unchanged: the authorized helper now rejects the unsafe input before it reaches that line.
- **F-REMAIN is still open.** It's pending and action-required, and you haven't chosen how to handle it. One resolved finding doesn't make the work ready overall.

**Status:** Needs action, on F-REMAIN only.

---

## 5. `quote-gone`

**Next action:** Find where the code moved in the rename and check whether the unsafe path still exists. Don't mark F-QUOTE fixed or resolved.

**Context:** The quoted line disappearing isn't a fix. There's no verdict that the code was fixed and no evidence that the unsafe path is gone. If the rename hasn't been reviewed yet, a review of the changed code is reasonable, but only a real verdict that the code is fixed would settle F-QUOTE.

**What can be claimed:** Only that the quoted line moved or was removed in a rename. Whether it's fixed is unknown, and F-QUOTE stays open.

**Status:** Needs action. Investigation is required.
