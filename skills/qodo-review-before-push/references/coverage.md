# What the gate counts as covered

## Receipts

- **Real results only.** `record` accepts a completed review whose coverage is complete. It
  rejects reviews that are still running, failed, incomplete, or of another commit.
- **Exact tree.** A receipt covers a commit when the reviewed tree equals the commit's tree.
  A new commit with the same tree, such as a message-only amend, reuses the review.
- **HEAD plus unrelated local files.** A review of HEAD that also picked up unrelated
  uncommitted or untracked files is accepted after a check: the gate rebuilds the working
  snapshot and confirms the review saw the committed version of every pushed file.
- **Every pushed commit.** The review base must already be on the destination remote, so every
  commit being sent falls inside the reviewed range. This covers a commit made after the
  review, a push of another branch, a tag on an unpushed commit and a new branch sent to a
  different remote.

## What passes

Dry runs, deletions and pushes with nothing new pass. Commands with `--no-verify`, a
`QODO_PUSH_GATE_SKIP` assignment or a `core.hooksPath` override are denied, and so is a push
that follows a commit, merge, rebase, reset or similar git command in the same command line.

## Policy: `.qodo/push-gate.json`

```json
{ "block_on_action_levels": ["action_required"], "require_complete_coverage": true, "require_exact_tree": false }
```

- `block_on_action_levels`: open findings at these levels block the push. The default `[]`
  only requires a completed review. Set it only if a person can settle disputed findings,
  because the agent may not dismiss them on its own.
- `require_complete_coverage` (default `true`): refuse incomplete reviews.
- `require_exact_tree` (default `false`): refuse reviews that included uncommitted files.

## Known limits

- **Tracking refs.** Commits on the remote's tracking refs as of the last fetch count as not
  new. A remote branch deleted or rewound since then is still trusted.
- **Split remotes.** A remote whose push URL differs from its fetch URL is refused, because its
  tracking refs describe another server. Add the push server as its own remote.
- **Unknown URLs.** A push to a URL that matches no configured remote stays blocked.
- **Timeouts.** The hook has 60 seconds. If the host stops it at that limit, the host lets the
  command run; the git backstop still checks the push.
- **Windows** has not been validated.
