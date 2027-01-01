# opencode-go (v3)

OpenCode Go model provider for OpenCode: a lifecycle install hook that
enables the `opencode` and `opencode-go` providers in the global opencode
config, plus the egress the OpenCode account sign-in and inference need.
No API key or host secret is required.

Declaration-only: no image content, no build args, nothing to build.

## Build / use

Point a sandbox at the mixin directory (`sbx` composes it at create):

```bash
sbx run <agent> . --kit ./mixins-v3/opencode-go
```

In a project's `sbxenv.yaml`, add it to the `kits:` list (pin `&ref=<tag>`
to a release, as the examples do):

```yaml
kits:
  - git+https://github.com/nikcio/docker-sandboxing.git#dir=mixins-v3/opencode-go   # OpenCode Go
```

Works on its own: the provider config is merged straight into the global
`${XDG_CONFIG_HOME:-$HOME/.config}/opencode/opencode.json(c)` (created if
missing) at sandbox creation, so it composes with the `opencode` mixin
but also works when opencode was installed by any other means.

## How it works

- **Sign-in.** Inside the TUI run `/connect` and choose **OpenCode**, then
  sign in with your OpenCode account. There is no proxy-managed secret.
- **Provider config.** The install hook merges
  `"enabled_providers": ["opencode", "opencode-go"]` into the global
  `${XDG_CONFIG_HOME:-$HOME/.config}/opencode/opencode.json(c)` (creating
  it if missing) at sandbox creation. It is idempotent and never touches
  keys owned by other mixins.

## Runtime egress

| Domain | Why |
| ------ | --- |
| `opencode.ai` + wildcard | Account sign-in, model catalog, inference, and web search |
