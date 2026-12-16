# gh-aw (v3)

Installs the [`gh-aw`](https://github.com/github/gh-aw) GitHub CLI extension
for GitHub Agentic Workflows and its `agentic-workflows` agent skill into
the agent home at startup when they are missing. `gh` itself ships with
the base image — this mixin does not install it.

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

## Arguments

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
- **Startup hook.** Runs as the agent user on every boot, checks whether
  the extension is installed and whether the skill exists at user scope
  for universal or OpenCode, and runs
  `gh extension install github/gh-aw` and
  `gh skill install github/gh-aw .github/skills/agentic-workflows/SKILL.md
  --allow-hidden-dirs --agent universal --scope user` when they are missing
  (pinning both with `--pin` when `ghAwVersion` is not `latest`). Existing
  installations are left untouched, preserving user-installed or upgraded
  copies. Failures log a warning instead of blocking the sandbox start.
- **Usage.** Once installed, verify with `gh aw version`, initialize a repo
  with `gh aw init`, create workflows with `gh aw new <name>`, and compile
  them with `gh aw compile`. The agent skill routes workflow authoring and
  debugging requests and loads its guides from `github/gh-aw`.

## Runtime egress

| Domain | Why |
| ------ | --- |
| `github.com`, `*.github.com` | `gh` API calls, extension/skill installs, workflow and action resolution |
| `*.githubusercontent.com` | Raw skill guides, release binaries, and assets |
| `github.github.com` | GitHub Agentic Workflows documentation |
