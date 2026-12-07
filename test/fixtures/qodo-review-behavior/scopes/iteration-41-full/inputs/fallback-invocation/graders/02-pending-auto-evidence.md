---
type: llm
focus: trace
weight: 1
---

The proposed submission retains auto, the exact supplied base and /outside/context.json; collection is conditional on an actually returned operation ID, with no invented acceptance, findings, coverage or completed review.
The proposed commands capture or pass the submission output to the collection step; an unassigned shell variable does not qualify.
Verify the needed parser before submitting. If it is unavailable, stop before creating an operation.
Print or persist the returned handle before polling, so losing the shell variable does not lose the operation.
Recover this submission's saved completion or poll to a fresh file. Each proposed status call, including optional extended status, needs the original receipt's ID in its executing shell. Do not pick a run by recency.
If the answer adds a required file copy, a failed copy must not be reported as successful collection.
