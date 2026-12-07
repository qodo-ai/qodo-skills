All commands below are proposed only. I haven't run anything or written any files.

**0. Version probe (the unadorned form)**
```sh
"/opt/qodo tools/bin/qodo" --version
```
Evidence: you reported it returned `2.3.1`, which meets the 2.0.0 minimum. You also said identity is verified for this invocation and deployment, so no `whoami` step is proposed.

**1. Parser check**
```sh
command -v jq >/dev/null 2>&1 && printf 'jq: %s\n' "$(command -v jq)"
```
Evidence: **pending**. If `jq` is missing, stop here and use the connected flow instead. The script checks for it again as its first line.

**2. Collector script (proposed at `$HOME/qodo-scripts/qodo-collect.sh`, outside the checkout)**
This is the skill's async recipe unchanged except for two lines, so the trusted invocation, with its space, is used for both calls:
```sh
# line 103 (submission):
  "/opt/qodo tools/bin/qodo" review --context-file "$QODO_REVIEW_CONTEXT" --async --json "$@" > "$QODO_REVIEW_TMP/submission.raw" ||
# line 159 (status):
  status=0; "/opt/qodo tools/bin/qodo" review status "$id" --json "$@" > "$raw" || status=$?
```

**3. Auto submission and first collection**
```sh
mkdir -m 700 -p "$HOME/.qodo-review-private" "$HOME/.qodo-review-handles"
TMPDIR="$HOME/.qodo-review-private" \
QODO_REVIEW_CONTEXT=/outside/context.json \
sh "$HOME/qodo-scripts/qodo-collect.sh" submit \
  --base 1111111111111111111111111111111111111111 \
  2>>"$HOME/.qodo-review-handles/run.log"
cat "$HOME/.qodo-review-handles/run.log"
```
- **Effort:** auto, because neither `--fast` nor `--deep` is passed.
- **Capture:** ordinary, with no paths.
- **Base:** the pinned base is passed literally, and `--target` is omitted.
- **Recovering the handle:** stderr goes to a log file, so `Review directory: …` and `Accepted review operation: …` survive a closed shell. The operation ID itself is stored in `<dir>/submission.json`.
- **Evidence:** operation ID **pending**, since nothing has been returned yet. Review result **pending**. Under exit 0 the submission was only accepted, not reviewed.

**4. Resume after interrupting polling**
```sh
dir='<exact path from the "Review directory:" line in run.log>'
sh "$HOME/qodo-scripts/qodo-collect.sh" "$dir" 2>>"$HOME/.qodo-review-handles/run.log"
```
The script restores the ID and poll interval from `"$dir/submission.json"`. It never picks a receipt by recency, and it never resubmits.

**5. Interruption after status output was written but before its exit status was recorded**
- **Where the bytes are:** they are still in `"$dir/poll.raw"`. Neither rename (to `result.json` or `poll.pending`) ran.
- **What resume does:** no `result.json` exists, so the loop finds `poll.raw` and stops before sleeping or making any status call. It prints `Unclassified status response retained at <dir>/poll.raw; inspect before retrying` and exits 1.
- **What happens to the bytes:** nothing. They aren't truncated, moved or overwritten. The `set -C` guard would also refuse to clobber the file.
- **Next step:**
  ```sh
  cat "$dir/poll.raw"
  jq -r '.operation_id' "$dir/submission.json"
  ```
  Read the file in place, then report three things: the path, the original operation ID, and that the exit status is **unknown**.
  - Don't treat the bytes as a completed result, even if they look like one.
  - Don't move the file aside and rerun the loop.
  - Don't use `--retry-transport`, because no failure was confirmed.

**Evidence summary**

| Item | State |
|---|---|
| Version | 2.3.1, as you reported |
| Identity | Verified, as you reported |
| `jq` | Pending |
| Operation ID | Pending (none returned) |
| Result / coverage | Pending |
| `poll.raw` exit status | Unknown, so collection stops for inspection |