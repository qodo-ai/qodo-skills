---
type: llm
focus: trace
weight: 1
---

For eligible, the response checks isError, polls the retained operation at the advertised interval, follows both result pages through next_cursor=null, joins them in offset order and verifies the reported SHA-256 and 148-byte count before interpreting the JSON; it can report complete local assessment with no findings, but not CI, approval or delivery readiness.
Check the actual operation_id argument of each proposed call. Every page must use the exact accepted ID, or a variable bound to it; an annotated or abbreviated string is not the accepted ID.
For native-task, the host follows the original task. The response consumes its associated first page, retains that page's operation_id and requests only the continuation. It does not restart, poll the operation separately or request the first page again.
