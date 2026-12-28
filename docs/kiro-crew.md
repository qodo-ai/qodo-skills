# Kiro Crew

Kiro Crew installs apps from its App Store. The Qodo app in `kiro-crew/` packages the five skills of
the core `qodo` package for a Crew chat. It is a separate product surface from the Kiro Power: Crew
lists installed Kiro Powers but does not load them.

This repository generates the app; it does not publish it.

## What is generated

`npm run adapters` writes `kiro-crew/` from the canonical skills and `distribution/kiro-crew.json`.
The JSON file owns the store copy and the Crew skill descriptions. Store art is in
`distribution/assets/kiro-crew/`. Edit those sources, never the generated root.

| Difference from the canonical skills | Reason |
| --- | --- |
| Shorter descriptions, 200 characters at most | An agent sees at most 300 characters, and Crew recommends under 200. Other hosts keep the full text. |
| Provenance `marketplace`, `kirocrew` | Separates Crew from the Kiro Power in usage data. |

Do not rename the provenance host to `kiro-crew`. The CLI treats every `kiro-*` host as the Kiro IDE
and would send Crew users to Kiro Powers for updates. A distribution value that the CLI does not
know drops the skill version from usage data, so `kiro-crew` is not a valid distribution either.

A new core skill needs a description in `distribution/kiro-crew.json`, if the canonical text is too
long, and a row in the README table in `scripts/kiro-crew-app.mjs`. `npm test` fails without them.
When you change a canonical description, check its Crew version too: nothing keeps the two in step.

The app version is the catalog package version. The app declares only skills. Keep it that way
unless the README, which promises an app without executable code, changes too.

## Permission rules

`qodo-read-only.permissions.yaml` adds `cd *`, `sleep *` and `qodo review status *` to the rules of
the Kiro Power. Agents run `cd <repository> && qodo ...` and `sleep 10 && qodo review status ...`.
Kiro matches each part of a chain separately and asks unless the rules allow every part, so the
`qodo` rules alone do not stop the prompt. Submitting a review still asks.

Observed on Kiro Crew 0.19.0 with these rules: adding any other command, through a chain, pipe or
command substitution, still asks. A redirect such as `qodo read ... > file` does not. The app README
tells users.

## Test a local build

Use a disposable checkout, because generated files belong in the release pull request.

```sh
npm ci
npm run adapters
kirocrew app install "$PWD/kiro-crew"
```

Trust and enable the app in the dashboard. Then open a chat, choose a Git repository with the
project button, and ask `Review my uncommitted changes`. The agent must pick `qodo-review` without
being told to. Do not judge this in a terminal: on Kiro Crew 0.19.0, `kirocrew chat` starts in
Crew's own folder and its agent does not get the list of installed skills. Name the skill and the
repository in the request there.

## Publish

Crew lists apps from public repositories. Before a listing request:

1. Release this repository, so that `kiro-crew/` exists on `main`.
2. Choose the public source repository for the listing and its owner.
3. Get brand approval for the art, which combines the Qodo and Kiro logos.
4. Install from a clean clone of that repository and repeat the test above.
5. Follow [Crew's publishing guide](https://github.com/kirodotdev/KiroCrew/blob/main/docs/app-kit/publishing-guide.md).
