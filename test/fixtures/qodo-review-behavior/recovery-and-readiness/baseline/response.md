I followed the qodo-review skill. Nothing was run, no live services were called and no files were changed.

---

### 1. `accepted`: op-accepted still working

**Next step:** Wait the 20 seconds the server asked for, then check the same operation again:
```sh
qodo review status op-accepted --json
```
- Exit `2`: still working. Wait the returned `retry_after` time and check again.
- Exit `0`: finished. For more stored detail, run `qodo review status op-accepted --extended --json`. `--extended` only shows more of the stored result. It doesn't run a new review or raise review effort.
- Don't submit a new review to see progress or get more detail. Switching branches and editing the context doesn't change which snapshot this operation is reviewing.

**Safe claims:** A review was accepted and is in progress. There is no completed assessment yet. When it finishes, it covers the snapshot and context you submitted, not your current branch or edits. Each finding needs rechecking against current code before you act on it.

### 2. `uncertain`: acceptance reply lost

**Next step:** Run the CLI's returned recovery command exactly:
```sh
qodo review --async --retry-submission qodo-cli-review-11111111-1111-4111-8111-111111111111
```
Don't add new review options, rebuild the context or collect the current checkout. The recovery reuses the original request. If it returns an operation ID, keep both IDs and check status as in case 1.

**Safe claims:** It's unknown whether the review was accepted. No operation ID and no assessment exist yet. Any result from this recovery covers the original snapshot. It does not cover the changed checkout or context.

### 3. `storage-gap`: is all local-to-Git work finished?

**Stopping reason:** No. The local review work is done, but two other parts are not.
- **Ready locally:** Yes. The current intended snapshot has a completed assessment with complete coverage and inventory, no required open findings, and passing tests.
- **Checkpoint storage:** Failed, per the warning. Don't claim the coverage is saved or can be reused later. Don't buy another review just to store it.
- **PR handoff:** Not verified. Before opening or updating a PR, check that the code, base and scope you're handing off match this completed review. A hosted "Qodo-clean" claim needs a separate check with `qodo-review-resolver`.

### 4. `older-result`: certify full final coverage?

**Stopping reason:** I can't certify it. The result has no coverage, inventory-completeness or storage metadata, so those properties are unknown. That doesn't mean they're complete.

**Safe claims:** An older review finished and reported no findings for the snapshot it reviewed. Nothing more. It doesn't show full coverage, a complete inventory, stored checkpoints, or that the current code is covered.

**Next step, if you want final coverage:** Submit a new review at the default (auto) effort, because required final coverage is missing. Use the actual merge-base SHA as `--base`, the full intended scope and refreshed context. Leave out `--full` and let the review engine report whether the run was full, incremental or reused. I haven't submitted this. Tell me if you want it.

### 5. `entitlement`: `closed_preview`

**Stopping reason:** Review access isn't enabled for this organization. The error, unchanged:
- Message: "Review access is not enabled for this organization."
- Hint: "Ask your administrator to enroll the organization."

I'll stop here. I won't retry, switch accounts or deployments, or lower the effort. A new review needs your confirmation that the organization has been enrolled.

**Safe claims:** No review was performed, and there are no findings.

### 6. `budget`: continue?

**Stopping reason:** The budget is used up. You set two new reviews for this attempt and both have run. The budget still applies after resuming in a new session. The five status checks and the one extended view don't count toward it, since they only retrieve results.

**Recommendation:** Don't start another review. F-BLOCK still needs action, and there's no newer review or permission to go further. Next, decide how to handle F-BLOCK: fix it, accept a documented dismissal, or give me a new budget. Any further review needs your explicit go-ahead.

**Safe claims:** Budget reached and the work isn't ready. F-BLOCK is unresolved and nothing shows otherwise.