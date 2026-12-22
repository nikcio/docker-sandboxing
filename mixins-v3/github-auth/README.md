# github-auth (v3)

Declares the optional proxy-managed runtime `github` credential (`GH_TOKEN`
sentinel) and its required GitHub allow-list hosts for workloads that do
not declare a `github` credential of their own.

Declaration-only: no image content, no build args, nothing to build.

## When to compose

Compose `github-auth` when running on a workload that declares no runtime
`github` credential (such as `shell`, `claude`, `codex`, `cursor`, `devin`,
`droid`, or `kiro`).

Do **not** compose `github-auth` alongside built-in agents that already
declare `(github, runtime)` — currently `opencode`, `copilot`, and
`docker-agent` — because v3 composition rejects two kits declaring the
same `(service, phase)`.

## Build / use

Add the mixin to the `kits:` list in your project's `sbxenv.yaml` (pin
`&ref=<tag>` to a release, as the [examples](../../examples) do):

```yaml
kits:
  - git+https://github.com/nikcio/docker-sandboxing.git#dir=mixins-v3/github-auth   # proxy-managed GitHub credential
  - git+https://github.com/nikcio/docker-sandboxing.git#dir=mixins-v3/github-cli    # git identity + gh update + GitHub egress
```

For local development, point `--kit` at the directory instead:
`sbx run shell . --kit ./mixins-v3/github-auth --kit ./mixins-v3/github-cli`.

## How it works

- **Credential.** Declares the optional proxy-managed `github` service
  (`GH_TOKEN` sentinel) for the runtime phase. The real token stays on
  the host; the proxy injects Bearer auth for API/raw hosts and HTTP
  Basic auth (`x-access-token`) for git over HTTPS. Register the token
  host-side with `sbx secret set github` (see
  [docs/github-pat.md](../../docs/github-pat.md)) and approve the
  injection when `sbx` prompts.
- **Composes with `repo-clone`.** `repo-clone` declares `service: github`
  for the `install` phase, so both compose without conflict.

## Runtime egress

| Domain | Why |
| ------ | --- |
| `github.com:443` | Git over HTTPS (credential inject target) |
| `api.github.com:443` | GitHub REST/GraphQL API (credential inject target) |
| `uploads.github.com:443` | Release asset uploads (credential inject target) |
| `raw.githubusercontent.com:443` | Raw repository files (credential inject target) |
