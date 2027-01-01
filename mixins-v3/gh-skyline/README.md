# gh-skyline (v3)

Installs the [`gh-skyline`](https://github.com/github/gh-skyline) GitHub CLI
extension, baked into the mixin image at build time and copied into the
agent home at sandbox creation. `gh skyline` generates 3D-printable STL
files from a user's GitHub contribution history. `gh` itself ships with the
base image — this mixin does not install it.

## Build / use

Add the mixin to the `kits:` list in your project's `sbxenv.yaml` (pin
`&ref=<tag>` to a release, as the examples do):

```yaml
kits:
  - git+https://github.com/nikcio/docker-sandboxing.git#dir=mixins-v3/gh-skyline   # gh skyline extension
```

For local development, point `--kit` at the directory instead:
`sbx run <agent> . --kit ./mixins-v3/gh-skyline`.

## Build arguments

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
- **Image build.** `gh-skyline.dockerfile` resolves `ghSkylineVersion`
  (`latest` via the GitHub releases redirect) and stages the multi-arch
  binary and `manifest.yml` under `/opt/gh-extensions/gh-skyline`.
- **Install hook.** Copies `/opt/gh-extensions/gh-skyline` into
  `${XDG_DATA_HOME:-$HOME/.local/share}/gh/extensions/gh-skyline` at
  sandbox creation (updating `manifest.yml`'s `path:` when the data dir
  differs from `/home/agent/.local/share`), with zero network calls and
  before the agent launches. Existing installations are left untouched.
- **Usage.** Generate the current year's STL with `gh skyline`, choose a
  year or range with `--year 2020` or `--year 2014-2024`, target another
  user with `--user <login>`, write to a chosen file with
  `--output <file>`, or preview ASCII art with `--art-only`.

## Runtime egress

| Domain | Why |
| ------ | --- |
| `github.com`, `*.github.com` | `gh` API calls, contribution data |
| `*.githubusercontent.com` | Raw content, avatars, release assets |
