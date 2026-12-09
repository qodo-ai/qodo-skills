Nothing below has been run. The skill only allows the async recipe once a JSON parser is confirmed, so the `jq` check is the first open item.

**0. Version probe** (the bare `--version` form; you report it already returned `2.3.1`)
```sh
"/opt/qodo tools/bin/qodo" --version
```
Identity and `review --help` were already confirmed for this invocation, so `whoami` and the help check aren't repeated.

**1. Parser gate**
```sh
command -v jq
```
If this prints nothing, stop. The async recipe can't be used, so switch to the connected (`--progress`) flow at the same auto effort, without `--async`.

**2. Auto submission**

Use the skill's async collector script (`references/cli-execution.md` → "Submit and collect") unchanged, except that both calls use the trusted invocation:
- line 105: `"/opt/qodo tools/bin/qodo" review --context-file "$QODO_REVIEW_CONTEXT" --async --json "$@" > …`
- line 169: `"/opt/qodo tools/bin/qodo" review status "$id" --json "$@" >&3 2>&4 || status=$?`

```sh
runs="$HOME/.qodo-review-runs"            # private, outside the checkout
mkdir -p "$runs" && chmod 700 "$runs"
TMPDIR="$runs" QODO_REVIEW_CONTEXT=/outside/context.json \
  sh /path/outside/checkout/qodo-collect.sh submit \
  --base 1111111111111111111111111111111111111111 \
  2>>"$runs/collector.log"
```
- Neither `--fast` nor `--deep` is passed, so the review runs at auto effort.
- `--base` is the pinned SHA, so `--target` is left out.
- Before the review starts, the script writes `Review directory: …` to `collector.log`. That line, not the terminal, is how you recover the handle.
- Submission exit 0 only means the review was accepted. The operation ID is whatever `.operation_id` the CLI writes into `<dir>/submission.json`. None exists yet.

**3. Collecting the stored result, including after closing the shell**
```sh
grep '^Review directory: ' "$HOME/.qodo-review-runs/collector.log"   # the one line for this run
dir='<that exact path>'
jq -er '.operation_id' "$dir/submission.json"                      # ID actually returned
sh /path/outside/checkout/qodo-collect.sh "$dir" 2>>"$HOME/.qodo-review-runs/collector.log"
```
On resume the script reads the ID and poll interval from that directory's `submission.json`, never from whichever receipt is newest. Exit codes: 0 means the result is in `$dir/result.json`, 2 means the review is still running, and 1 means failed or unavailable (follow the bounded recovery; never assume no findings).

**4. Interruption after status bytes are written but before the exit status is recorded**
- Each status call writes to `$dir/poll.raw`, opened with noclobber (`set -C`), so an existing file is never truncated.
- If you stop it at that point, `poll.raw` keeps the partial or complete bytes, and no `.pending`, `.failed` or `result.json` file is created.
- On resume, before any sleep or new status call, the loop stops with: `Unclassified status response retained at $dir/poll.raw; inspect before retrying` (exit 1). The bytes stay where they are, unread and unmoved. No new poll is sent.
- The exit status of that call is unknown. Even if the bytes look like a finished review, they can't be treated as a result. Report the path, the original operation ID and the missing exit status. Don't move `poll.raw` aside and rerun the loop as routine recovery. `--retry-transport` doesn't apply, because there's no classified `fetch failed` record.

**Pending evidence**

| Item | State |
|---|---|
| Version is 2.3.1, which meets the 2.0.0 minimum | Supplied by you; not re-run |
| Identity, and help showing `--base`/`--async`/`--json`/`status` | Supplied by you; not re-run |
| `jq` available | **Unverified**; this gates steps 2–3 |
| `/outside/context.json` is complete UTF-8, has no BOM and is outside the diff | Unverified |
| Base `1111…` exists on the remote | Unverified |
| Submission accepted / operation ID | None; pending a real submission |
| Review completed, findings, coverage, operation-ID match | None; pending collection |
| Interrupted `poll.raw` | Not happened; if it does, the exit status stays unknown and collection is blocked until the file is inspected |