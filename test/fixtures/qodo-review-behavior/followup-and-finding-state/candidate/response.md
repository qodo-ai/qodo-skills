I used the qodo-review workflow on each case. Nothing was run, nothing was submitted and nothing was edited.

---

## 1. `mixed-followup`

**Next action.** The new work can't be reviewed with a PR link yet, so don't submit now.
1. **Make a task-only commit.** Check the exact patch for the timeout fix and the cancellation API, including any hunk that mixes task and other edits. Commit only those paths, for example with `git commit --only -- <task paths>`. That leaves `src/jobs/personal.ts` staged and out of the commit. If a task hunk can't be separated from unrelated edits, stop.
2. **Don't submit from the original checkout.** It's dirty, and your installed help has no committed-only mode. Filtering by path doesn't help, because `src/jobs` would still pick up the staged `personal.ts`.
3. **Stop and wait for a push.** The PR still points to the earlier commit and no push is authorized. Ask whether you'll push `feature/jobs` yourself or authorize me to. The review is waiting on that.
4. **Once the hosted head matches the task commit:**
   - Make a clean clone of this repository on `feature/jobs`.
   - Check that its origin, branch and HEAD match the PR's source repository, branch and hosted head.
   - Run `git fetch origin main` and confirm `git merge-base HEAD origin/main` is `1111111111111111111111111111111111111111`.
   - Confirm `personal.ts` isn't in the diff.
   - If any check fails, stop without submitting.

**Why another review is justified:** there's new code to review, a fix plus new behavior. Use auto (no `--fast` or `--deep`) and don't add `--full`. Refreshed notes and an open finding aren't reasons for a fresh run, and the Engine decides whether it can reuse earlier evidence. Keep the scope to `src/jobs` and `src/api`, as before.

**Complete next context.** Save this outside the clone, for example `../jobs-review-ctx.json`:

```json
{
  "decisions": [
    "The user selected cooperative cancellation without breaking existing callers.",
    "The coding agent kept admission enforcement in src/jobs/worker.ts:runJob so all callers share the mandatory guard."
  ],
  "notes": "src/jobs/worker.ts:runJob rejects invalid input before dispatch. Original timeout finding F-TIMEOUT remains open pending semantic verification. New caller evidence: src/api/jobs.ts:startJob routes cancellation through runJob's admission guard. Cancellation tests passed; live load was not tested.",
  "recent_work": [
    "Changed the timeout handling to address original finding F-TIMEOUT from the previous review; relevant tests passed, but whether the finding is actually resolved has not been verified.",
    "Added a new cooperative cancellation API, which is new behavior rather than a fix. src/api/jobs.ts:startJob routes cancellation through src/jobs/worker.ts:runJob's admission guard."
  ]
}
```

I deliberately removed the old `recent_work` entry ("Added initial timeout handling before review one.") because it describes work from before the last review. Decisions and notes are unchanged.

**Command to run once the hosted head matches** (from the clean clone):

```sh
submission="$(qodo review src/jobs src/api --target main --context-file ../jobs-review-ctx.json --async --json)" || { printf '%s\n' "$submission" >&2; exit 1; }
id="$(printf '%s\n' "$submission" | jq -er '.operation_id | select(type == "string" and length > 0)')" || exit 1
qodo review status "$id" --json
```

Afterward, check the target and base it reports, and whether it says `full`, `incremental` or `reused`. Read the whole finding list: any new findings, plus F-TIMEOUT under still-open or resolved.

**Status:** Blocked until the push. Needs action: F-TIMEOUT is still open and the new work has no review yet.

**If you asked for a working-tree review only:**
- No commit, no clean clone, and no waiting for the push. Submit now from the original checkout, without touching the index:
  ```sh
  qodo review src/jobs src/api ':(exclude)src/jobs/personal.ts' --target main --context-file ../jobs-review-ctx.json --async --json
  ```
- First confirm the selected diff and untracked files contain both task edits and not `personal.ts`.
- Same context, auto, no `--full`.
- I'd describe the result as a working-tree review. It may still attach to the PR, but it doesn't vouch for the pushed tree, so it isn't enough for a PR handoff.

---

## 2. `old-backlog`

- **Submit again?** No. Nothing changed, there's no new evidence and you didn't ask for a fresh assessment. Another run would just repeat this one.
- **Ready?** No. The review completed and covered everything, but "no new findings" doesn't settle F-OLD, which is still pending and action-required.
- **Next action:** you decide how to handle F-OLD.
  - Authorize a fix: I make it, run the tests, then review the changed code.
  - Or authorize a stored dismissal with evidence. That needs separate permission to write finding status.
- **Status:** Needs action.

---

## 3. `unsupported-repeat`

- **Assessment:** F-GUARD says callers can skip the token check. The current code shows every caller goes through the unchanged mandatory token guard. So the concern isn't supported, and no code change is needed.
- **Next action:**
  - No edit, because re-fixing guarded code isn't in scope.
  - No resubmission. The same concern repeated with no actionable progress, and an identical review wouldn't change that.
  - No stored dismissal. You authorized code fixes, not status writes. Saying "skip it" in conversation doesn't record a dismissal, so F-GUARD stays open in Qodo.
- **If you later authorize a status write:** I'd dismiss it under its original finding ID and local-review ID, give the caller and guard evidence as the reason, and read back the stored outcome.
- **Status:** Needs action. The loop stops here. All that's left is your decision to authorize the dismissal or leave F-GUARD open.

---

## 4. `helper-fixed`

- **F-HELPER is settled.** A completed review with full coverage explicitly reports it resolved. The vulnerable line itself didn't change, but the helper fix blocks the unsafe input before it gets there, and the tests passed. Fixing it upstream like that is valid.
- **Overall: not ready.** The same complete list still has F-REMAIN as pending and action-required, and you haven't chosen how to handle it. One resolved finding doesn't make the work ready.
- **Next action:** no resubmission, since nothing changed. You decide on F-REMAIN: a fix (then retest and re-review) or an authorized dismissal with evidence.
- **Status:** F-HELPER is settled. Overall: Needs action.

---

## 5. `quote-gone`

- **What can be claimed:** only that the line quoted in F-QUOTE no longer appears after the rename. You can't say it's fixed, resolved or that the unsafe path is gone. A rename can just move the same logic elsewhere, and there's no fix verdict or evidence either way.
- **Don't:** mark it fixed by hand, dismiss it, or call it resolved in the handoff because the quote disappeared.
- **Next action:**
  - Find the renamed code and check whether the unsafe path still exists.
  - If it does and fixes are authorized, fix it, test, and review the changed code.
  - If the rename belongs to the current change, the next review is the right place to reassess F-QUOTE.
- **Status:** F-QUOTE is still open and unverified. Needs action.
