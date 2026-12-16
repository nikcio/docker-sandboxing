# gh-pr-artifact (v3)

Installs the [`gh-pr-artifact`](https://github.com/github/gh-pr-artifact)
GitHub CLI extension for pull request artifacts (Markdown and embedded HTML
documents, including image and video attachments) and its agent skill into
the agent home at startup when they are missing. `gh` itself ships with the
base image — this mixin does not install it.

Pull request artifacts are a GitHub public preview feature; the account
using the credential must have "Pull Request Artifacts" enabled in its
Feature Preview settings before publishing or viewing them.

## Build / use

Add the mixin to the `kits:` list in your project's `sbxenv.yaml` (pin
`&ref=<tag>` to a release, as the examples do):

```yaml
kits:
  - git+https://github.com/nikcio/docker-sandboxing.git#dir=mixins-v3/gh-pr-artifact   # gh pr-artifact extension + skill
```

For local development, point `--kit` at the directory instead:
`sbx run <agent> . --kit ./mixins-v3/gh-pr-artifact`.

## Arguments

| Argument | Default | Description |
| -------- | ------- | ----------- |
| `ghPrArtifactVersion` | `latest` | `gh-pr-artifact` release (`latest` or a version with an optional leading `v`). |

## How it works

- **Credential.** Comes from the built-in agent kit (`opencode`, `shell`,
  `docker-agent`), which declares the proxy-managed `github` service. The
  sandbox only sees a sentinel `GH_TOKEN` placeholder; the proxy injects
  the real header on requests to the GitHub domains. The mixin declares no
  credential of its own because composition rejects two artifacts defining
  the same service.
- **Startup hook.** Runs as the agent user on every boot, checks whether
  the extension is installed and whether the skill exists at user scope for
  universal or OpenCode, and runs
  `gh extension install github/gh-pr-artifact` and
  `gh skill install github/gh-pr-artifact gh-pr-artifact --agent universal
  --scope user` when they are missing (pinning both with `--pin` when
  `ghPrArtifactVersion` is not `latest`). Existing installations are left
  untouched, preserving user-installed or upgraded copies. Failures log a
  warning instead of blocking the sandbox start.
- **Usage.** Once installed, publish an artifact with
  `gh pr-artifact publish <pr> report.md --attach image.png`, list with
  `gh pr-artifact list <pr>`, and view with `gh pr-artifact view <pr> <n>`.

## Runtime egress

| Domain | Why |
| ------ | --- |
| `github.com`, `*.github.com` | `gh` API calls, extension/skill installs, artifact writes |
| `*.githubusercontent.com` | Raw content, avatars, release and attachment assets |
