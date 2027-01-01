# gh-stack (v3)

Installs the [`gh-stack`](https://github.com/github/gh-stack) GitHub CLI
extension for stacked pull requests and exposes its agent skill via
`com.docker.sandbox/agent-skill@1`. Both are baked into the mixin image at
build time; `gh` itself ships with the base image. Stacked PRs also need
Git 2.36+.

## Build / use

Add the mixin to the `kits:` list in your project's `sbxenv.yaml` (pin
`&ref=<tag>` to a release, as the examples do):

```yaml
kits:
  - git+https://github.com/nikcio/docker-sandboxing.git#dir=mixins-v3/gh-stack   # gh stack extension + skill
```

For local development, point `--kit` at the directory instead:
`sbx run <agent> . --kit ./mixins-v3/gh-stack`.

## Build arguments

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
- **Image build.** `gh-stack.dockerfile` resolves `ghStackVersion`
  (`latest` via the GitHub releases redirect) and stages the multi-arch
  binary and `manifest.yml` under `/opt/gh-extensions/gh-stack`, plus the
  matching tag's `skills/gh-stack` directory under
  `/usr/share/sbx-skills/gh-stack`.
- **Agent skill.** Declares `com.docker.sandbox/agent-skill@1` (`optional:
  true`) pointing at `/usr/share/sbx-skills/gh-stack` so compatible
  runtimes attach the skill natively without a startup download.
- **Install hook.** Copies `/opt/gh-extensions/gh-stack` into
  `${XDG_DATA_HOME:-$HOME/.local/share}/gh/extensions/gh-stack` at sandbox
  creation (updating `manifest.yml`'s `path:` when the data dir differs
  from `/home/agent/.local/share`), with zero network calls and before the
  agent launches. Existing installations are left untouched.
- **Usage.** Start a stack with `gh stack init`, add branches with
  `gh stack add <branch>`, push with `gh stack push`, open or update PRs
  with `gh stack submit --auto`, and inspect with `gh stack view --json`.
  The agent skill explains non-interactive stack workflows to coding
  agents.

## Runtime egress

| Domain | Why |
| ------ | --- |
| `github.com`, `*.github.com` | `gh` API calls, PR and stack updates, update checks |
| `*.githubusercontent.com` | Raw content, avatars, release assets |
