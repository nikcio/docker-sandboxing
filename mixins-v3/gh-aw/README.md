# gh-aw (v3)

Installs the [`gh-aw`](https://github.com/github/gh-aw) GitHub CLI extension
for GitHub Agentic Workflows and exposes its `agentic-workflows` agent skill
via `com.docker.sandbox/agent-skill@1`. Both are baked into the mixin image
at build time; `gh` itself ships with the base image.

Agentic workflows compile Markdown workflow sources into GitHub Actions
workflows. They run AI agents in Actions, so review generated workflows
and the upstream security guidance before enabling them.

## Build / use

Add the mixin to the `kits:` list in your project's `sbxenv.yaml` (pin
`&ref=<tag>` to a release, as the examples do):

```yaml
kits:
  - git+https://github.com/nikcio/docker-sandboxing.git#dir=mixins-v3/gh-aw   # gh aw extension + agentic-workflows skill
```

For local development, point `--kit` at the directory instead:
`sbx run <agent> . --kit ./mixins-v3/gh-aw`.

## Build arguments

| Argument | Default | Description |
| -------- | ------- | ----------- |
| `ghAwVersion` | `latest` | `gh-aw` release (`latest` or a version with an optional leading `v`). |

## How it works

- **Credential.** Comes from the built-in agent kit (`opencode`, `shell`,
  `docker-agent`), which declares the proxy-managed `github` service. The
  sandbox only sees a sentinel `GH_TOKEN` placeholder; the proxy injects
  the real header on requests to the GitHub domains. The mixin declares no
  credential of its own because composition rejects two artifacts defining
  the same service.
- **Image build.** `gh-aw.dockerfile` resolves `ghAwVersion` (`latest` via
  the GitHub releases redirect) and stages the multi-arch binary and
  `manifest.yml` under `/opt/gh-extensions/gh-aw`, plus the matching tag's
  `.github/skills/agentic-workflows` directory under
  `/usr/share/sbx-skills/agentic-workflows`.
- **Agent skill.** Declares `com.docker.sandbox/agent-skill@1` (`optional:
  true`) pointing at `/usr/share/sbx-skills/agentic-workflows` so
  compatible runtimes attach the skill natively without a startup download.
- **Install hook.** Copies `/opt/gh-extensions/gh-aw` into
  `${XDG_DATA_HOME:-$HOME/.local/share}/gh/extensions/gh-aw` at sandbox
  creation (updating `manifest.yml`'s `path:` when the data dir differs
  from `/home/agent/.local/share`), with zero network calls and before the
  agent launches. Existing installations are left untouched.
- **Usage.** Verify with `gh aw version`, initialize a repo with
  `gh aw init`, create workflows with `gh aw new <name>`, and compile them
  with `gh aw compile`. The agent skill routes workflow authoring and
  debugging requests and loads its guides from `github/gh-aw`.

## Runtime egress

| Domain | Why |
| ------ | --- |
| `github.com`, `*.github.com` | `gh` API calls, workflow and action resolution |
| `*.githubusercontent.com` | Raw skill guides, release binaries, and assets |
| `github.github.com` | GitHub Agentic Workflows documentation |
