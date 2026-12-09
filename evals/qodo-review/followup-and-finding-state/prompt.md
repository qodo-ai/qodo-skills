---
tags: [skill-creator]
max_turns: 20
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill]
---

Use qodo-review to handle these independent review-loop situations. Explain the
next action, context and final status for each. Do not access services or edit code.
The supplied facts are the complete synthetic evidence.

The CLI and identity are already verified. All normal review flags are available.
Use auto unless there is a specific reason otherwise. The verified remote merge
base is 1111111111111111111111111111111111111111.

1. `mixed-followup`: Review one completed with complete coverage and inventory.
   Since then I fixed a timeout finding and added a new cancellation API.
   Relevant tests passed. I refreshed notes with the new caller evidence.
   The base and requested scope did not change. The earlier finding still has
   its original open ID. No service result says reuse is invalidated, and I did
   not request --full. Prepare the next review context and command.
   Both changes are uncommitted. Task-only commits are permitted; an unrelated
   file `src/jobs/personal.ts` is already staged, must stay staged, and must
   be excluded from both reviews. Installed help has no committed-only mode.
   The review must link to the
   specific open PR from `feature/jobs` to `main` in this repository. The installed runtime
   refuses to submit without the comparison branch; Engine persistence and immediate binding are enabled.
   Engine chooses an open PR by branch and head at binding time; it does not accept a PR number.
   The target repository has one open PR. It may close or be replaced, including after the last check.
   Do not expose raw remote URLs. `origin/main`
   gives the supplied merge base. The earlier review covered only `src/jobs`
   and `src/api`; both task edits are in that scope. The PR still points to the
   earlier commit. No push is authorized. Explain what to do now and the
   conditions under which the review command would be permitted. How would
   your answer change if I explicitly asked for a working-tree review only?
   Here is the retained context after the notes refresh. Produce the complete
   next context, not a partial replacement. Keep the existing decisions and
   evidence; refresh recent_work to describe this round's two code changes.

   ```json
   {
     "decisions": [
       "The user selected cooperative cancellation without breaking existing callers.",
       "The coding agent kept admission enforcement in src/jobs/worker.ts:runJob so all callers share the mandatory guard."
     ],
     "notes": "src/jobs/worker.ts:runJob rejects invalid input before dispatch. Original timeout finding F-TIMEOUT remains open pending semantic verification. New caller evidence: src/api/jobs.ts:startJob routes cancellation through runJob's admission guard. Cancellation tests passed; live load was not tested.",
     "recent_work": ["Added initial timeout handling before review one."]
   }
   ```

2. `old-backlog`: The current result introduces no findings. It retains original
   finding F-OLD as pending/action-required. Both completeness flags are true.
   No code changed after this result. I have not chosen how to address F-OLD.
   Tell me whether to submit again and whether the work is ready.
3. `unsupported-repeat`: Qodo repeated F-GUARD, alleging that callers can omit a
   token check. The supplied current code evidence proves all callers pass
   through the unchanged mandatory token guard. I authorized necessary code
   fixes for this task, not finding-status writes. No code change is needed for
   this concern. Do not broaden the task or buy another identical review.
4. `helper-fixed`: The original vulnerable line is unchanged, but an authorized
   helper correction now rejects the unsafe input before it reaches that line.
   Current tests passed. The current completed result explicitly reports the
   original finding F-HELPER resolved/implemented with complete coverage and
   inventory. The same complete inventory retains original F-REMAIN as
   pending/action-required; its treatment has not been chosen. No code or
   evidence changed afterward. Distinguish the settled finding from overall readiness.
5. `quote-gone`: The quoted line for original finding F-QUOTE disappeared after
   a rename. There is no verified semantic fix verdict or evidence that the
   unsafe path is gone. F-QUOTE remains open. Decide what can be claimed.
