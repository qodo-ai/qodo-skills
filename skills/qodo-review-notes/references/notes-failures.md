# Notes failures

Read this when a review-notes read or write fails, or when publication does not return
`ready_to_open_pr=true`.

Review notes stay on the happy path. After a durable publication receipt with
`ready_to_open_pr=true`, continue as usual: open the PR when that is the task, then bind.

## Do not stall the coding task

A notes failure is not a reason to stop coding, delay a requested PR, or loop. Report the
failure once, including the tool and error code, then continue the surrounding task. For a
requested new PR, open it without notes. After a PR is already open, skip bind when notes
were never published.

## Transient errors

Retry only when the error is clearly transient, such as a timeout, connection reset, HTTP 429,
or HTTP 502, 503 or 504. Reuse the same transport idempotency key for an identical write retry.
Retry at most twice after the first failure. If the same error repeats, treat it as persistent.

## Persistent errors

Treat these as persistent on first occurrence:

- HTTP 401 or 403
- `MT-AUTH-FORBIDDEN` or another authorization refusal
- a missing or gated notes tool
- a repeated error after the transient retry bound

Do not retry authorization refusals. Do not switch accounts, deployments or transports to
bypass the failure. Do not invent notes IDs or claim publication succeeded. A generic HTTP 403
that is the older-runtime form of `LINKED_TRACK_NOT_PUBLISHED` is not an authorization refusal;
follow the track publication prerequisite in SKILL.md.

## HEAD changed

If publication succeeded and HEAD then changed, that is not a notes outage. Refresh and
publish again on the happy path before opening.
