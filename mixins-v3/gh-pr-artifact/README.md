# gh-pr-artifact (v3)

Installs the [`gh-pr-artifact`](https://github.com/github/gh-pr-artifact)
GitHub CLI extension for pull request artifacts (Markdown and embedded HTML
documents, including image and video attachments) and exposes its agent
skill via `com.docker.sandbox/agent-skill@1`. Both are baked into the
mixin image at build time; `gh` itself ships with the base image.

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

## Build arguments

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
- **Image build.** `gh-pr-artifact.dockerfile` resolves
  `ghPrArtifactVersion` (`latest` via the GitHub releases redirect) and
  stages the multi-arch binary and `manifest.yml` under
  `/opt/gh-extensions/gh-pr-artifact`, plus the matching tag's
  `skills/gh-pr-artifact` directory under
  `/usr/share/sbx-skills/gh-pr-artifact`.
- **Agent skill.** Declares `com.docker.sandbox/agent-skill@1` (`optional:
  true`) pointing at `/usr/share/sbx-skills/gh-pr-artifact` so compatible
  runtimes attach the skill natively without a startup download.
- **Install hook.** Copies `/opt/gh-extensions/gh-pr-artifact` into
  `${XDG_DATA_HOME:-$HOME/.local/share}/gh/extensions/gh-pr-artifact` at
  sandbox creation (updating `manifest.yml`'s `path:` when the data dir
  differs from `/home/agent/.local/share`), with zero network calls and
  before the agent launches. Existing installations are left untouched.
- **Usage.** Publish an artifact with
  `gh pr-artifact publish <pr> report.md --attach image.png`, list with
  `gh pr-artifact list <pr>`, and view with `gh pr-artifact view <pr> <n>`.

## Runtime egress

| Domain | Why |
| ------ | --- |
| `github.com`, `*.github.com` | `gh` API calls, artifact writes |
| `*.githubusercontent.com` | Raw content, avatars, release and attachment assets |
