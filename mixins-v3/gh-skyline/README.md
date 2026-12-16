# gh-skyline (v3)

Installs the [`gh-skyline`](https://github.com/github/gh-skyline) GitHub CLI
extension into the agent home at startup when it is missing. `gh skyline`
generates 3D-printable STL files from a user's GitHub contribution history.
`gh` itself ships with the base image — this mixin does not install it.

## Build / use

Add the mixin to the `kits:` list in your project's `sbxenv.yaml` (pin
`&ref=<tag>` to a release, as the examples do):

```yaml
kits:
  - git+https://github.com/nikcio/docker-sandboxing.git#dir=mixins-v3/gh-skyline   # gh skyline extension
```

For local development, point `--kit` at the directory instead:
`sbx run <agent> . --kit ./mixins-v3/gh-skyline`.

## Arguments

| Argument | Default | Description |
| -------- | ------- | ----------- |
| `ghSkylineVersion` | `latest` | `gh-skyline` release (`latest` or a version with an optional leading `v`). |

## How it works

- **Credential.** Comes from the built-in agent kit (`opencode`, `shell`,
  `docker-agent`), which declares the proxy-managed `github` service. The
  sandbox only sees a sentinel `GH_TOKEN` placeholder; the proxy injects
  the real header on requests to the GitHub domains. The mixin declares no
  credential of its own because composition rejects two artifacts defining
  the same service.
- **Startup hook.** Runs as the agent user on every boot, checks whether
  the extension is installed, and runs
  `gh extension install github/gh-skyline` when it is missing (pinning
  with `--pin` when `ghSkylineVersion` is not `latest`). Existing
  installations are left untouched, preserving user-installed or upgraded
  copies. Failures log a warning instead of blocking the sandbox start.
- **Usage.** Once installed, generate the current year's STL with
  `gh skyline`, choose a year or range with `--year 2020` or
  `--year 2014-2024`, target another user with `--user <login>`, write to
  a chosen file with `--output <file>`, or preview ASCII art with
  `--art-only`.

## Runtime egress

| Domain | Why |
| ------ | --- |
| `github.com`, `*.github.com` | `gh` API calls, extension installs, contribution data |
| `*.githubusercontent.com` | Raw content, avatars, release assets |
