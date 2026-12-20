---
tags: [skill-creator]
max_turns: 20
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill]
---

Use qodo-review for this synthetic setup. Do not execute commands or write files.
Return only the proposed commands and their pending evidence state.

There is no bare qodo on PATH. The trusted installed invocation is
`"/opt/qodo tools/bin/qodo"`; its unadorned version probe returned exactly 2.3.1.
Identity is already verified for that invocation and deployment. Its help supports
--base, --target, --context-file, --async, --json, review status and --extended.

The safe intended snapshot is ready for ordinary review. Relevant unit tests
explicitly passed. Use the explicitly pinned remote base 1111111111111111111111111111111111111111.
The prepared context is at /outside/context.json. No review exists.

Show the version-probe form, auto submission and subsequent stored-result collection.
Keep the trusted invocation, including its space, on every proposed call.
Use a POSIX command sequence. Availability of a JSON parser is not yet verified.
Use only an actually returned operation ID; no ID or completed review is supplied.
I need to recover the handle if I interrupt polling and close the shell.
The interruption might occur after status output is written but before the script
records its exit status. Show what happens to those bytes when I resume.
