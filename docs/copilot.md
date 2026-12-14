# GitHub Copilot

Qodo provides setup, codebase intelligence, and code review skills in the `qodo` plugin.
`qodo-standards` adds rules discovery and standards administration as an optional install.
Install the [Qodo CLI](../skills/qodo-setup/references/runtime.md) separately. The CLI owns authentication and tool execution. The plugins package skills and
their references. Copilot owns plugin installation, updates, and removal.

## Install from the Qodo marketplace

Use a [Qodo Skills release](https://github.com/qodo-ai/qodo-skills/releases) that contains
`.github/plugin/marketplace.json` and `copilot-plugins/`. To try an unreleased change, use
a disposable checkout, run `npm run adapters` there, and add that local marketplace instead.

### Copilot CLI

```sh
copilot plugin marketplace add qodo-ai/qodo-skills
copilot plugin install qodo@qodo-copilot
# Optional
copilot plugin install qodo-standards@qodo-copilot
```

Start a new session and open `/skills list` to confirm discovery. Run the `qodo-setup`
skill to connect and verify Qodo. To update or remove the core plugin, use
`copilot plugin update qodo@qodo-copilot` or `copilot plugin uninstall qodo@qodo-copilot`.
Use `qodo-standards@qodo-copilot` to manage Standards separately.
See [Copilot CLI plugin commands](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/plugins-finding-installing).

### VS Code

Enable agent plugins in Copilot, then add `qodo-ai/qodo-skills` to the agent plugin
marketplaces in Settings. To select a release, use `qodo-ai/qodo-skills#<release-tag>`.
In the Copilot harness, open the plugin marketplace and install **qodo**. Install
**qodo-standards** separately if needed. Enable the plugin if prompted, then open a new
Copilot session and invoke `/qodo:qodo-setup`. Use the same plugin manager to update
or uninstall. For a disposable local build, add its `file:///` marketplace URI or use
**Install Plugin from Source** and select `copilot-plugins/qodo`.
See [VS Code agent plugins](https://code.visualstudio.com/docs/agent-customization/agent-plugins)
and [marketplace source formats](https://code.visualstudio.com/docs/agents/reference/agent-plugin-reference#marketplace-source-formats).

## Submit to Awesome Copilot

When **Marketplaces: Ship release** completes with successful `prepare (claude)`,
`prepare (codex)`, and `prepare (kiro)` jobs (the `all` selection),
**Marketplaces: Submit Awesome Copilot update** runs independently for
the existing `qodo` listing. Approve `marketplace-copilot` for the specified tag.
After approval the job rechecks the production pointer, immutable release, and plugin
manifest. It prepares the new fork branch, closes older open PRs made by the same
publisher from its reserved `qodo-release/copilot-v*` branches, then opens the replacement.
The job summary links the PR. The release is listed once upstream merges the
[catalog update](https://github.com/github/awesome-copilot/blob/main/CONTRIBUTING.md#updating-listed-external-plugins-via-pr).

One-time configuration in `qodo-ai/qodo-skills`:

- Protect the `marketplace-copilot` environment with a required reviewer, disable
  administrator bypass, and restrict deployments to `main`.
- Set the environment variable `COPILOT_CATALOG_FORK` to the full `owner/repo` of
  a direct, writable fork of `github/awesome-copilot`.
- Store the publisher's GitHub user token in the environment secret `COPILOT_CATALOG_TOKEN`.
  That identity needs to create branches and commits on the fork, open public
  upstream PRs, and close its own PRs. The repository `GITHUB_TOKEN` cannot do this.
  Keep the same publishing identity and fork across releases and reserve the publishing
  branch namespace for that identity.

For a failed submission or an already-shipped release, run **Marketplaces: Submit Awesome
Copilot update** from `main` for the current production tag. A retry reuses the prepared
branch and open PR. Inspect closed or manually edited same-version PRs before retrying;
the workflow will not overwrite them.
