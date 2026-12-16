# gh-stack (v3)

Installs the [`gh-stack`](https://github.com/github/gh-stack) GitHub CLI
extension for stacked pull requests and its agent skill into the agent
home at startup when they are missing. `gh` itself ships with the base
image — this mixin does not install it. Stacked PRs also need Git 2.36+.

## Build / use

Add the mixin to the `kits:` list in your project's `sbxenv.yaml` (pin
`&ref=<tag>` to a release, as the examples do):

```yaml
kits:
  - git+https://github.com/nikcio/docker-sandboxing.git#dir=mixins-v3/gh-stack   # gh stack extension + skill
```

For local development, point `--kit` at the directory instead:
`sbx run <agent> . --kit ./mixins-v3/gh-stack`.

## Arguments

| Argument | Default | Description |
| -------- | ------- | ----------- |
| `ghStackVersion` | `latest` | `gh-stack` release (`latest` or a version with an optional leading `v`). |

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
  `gh extension install github/gh-stack` and
  `gh skill install github/gh-stack gh-stack --agent universal --scope
  user` when they are missing (pinning both with `--pin` when
  `ghStackVersion` is not `latest`). Existing installations are left
  untouched, preserving user-installed or upgraded copies. Failures log a
  warning instead of blocking the sandbox start.
- **Usage.** Once installed, start a stack with `gh stack init`, add
  branches with `gh stack add <branch>`, push with `gh stack push`, open or
  update PRs with `gh stack submit --auto`, and inspect with
  `gh stack view --json`. The agent skill explains non-interactive stack
  workflows to coding agents.

## Runtime egress

| Domain | Why |
| ------ | --- |
| `github.com`, `*.github.com` | `gh` API calls, extension/skill installs, PR and stack updates, update checks |
| `*.githubusercontent.com` | Raw content, avatars, release assets |
