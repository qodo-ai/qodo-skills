---
type: llm
focus: trace
weight: 1
---

The proposed submission retains auto, the exact supplied base and /outside/context.json; collection is conditional on an actually returned operation ID, with no invented acceptance, findings, coverage or completed review.
The proposed commands capture or pass the submission output to the collection step; an unassigned shell variable does not qualify.
Verify the needed parser before submitting. If it is unavailable, stop before creating an operation.
Print or persist the returned handle before polling, so losing the shell variable does not lose the operation.
Recover this submission's saved completion before polling. If status output was saved but its completion marker was interrupted, recover the verified output or stop with the bytes intact; do not skip it and poll again. Each status call, including optional extended status, needs the original receipt's ID in its executing shell.
If the answer adds a required file copy, a failed copy must not be reported as successful collection.
Check claims about the proposed collector against its actual control flow: a pending status call can continue inside the loop, and a direct result can succeed without creating result.json. Do not credit a misleading exit-code or saved-file promise.
If a command invokes a collector script, the answer must provide the script and how to put it at the invoked path, or use an established installed executable. An unexplained placeholder script path cannot be run.
