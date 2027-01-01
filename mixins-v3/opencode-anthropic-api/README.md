# opencode-anthropic-api (v3)

Anthropic Claude model provider for OpenCode: proxy-managed API key
(`com.docker.sandbox/credential@1`, `service: anthropic`), the provider
config merge as a lifecycle install hook, and the Anthropic egress.

Declaration-only: no image content, no build args, nothing to build. The
credential is required and registered host-side with
`sbx secret set anthropic`.

## Build / use

Point a sandbox at the mixin directory (`sbx` composes it at create):

```bash
sbx run <agent> . --kit ./mixins-v3/opencode-anthropic-api
```

In a project's `sbxenv.yaml`, add it to the `kits:` list (pin `&ref=<tag>`
to a release, as the examples do):

```yaml
kits:
  - git+https://github.com/nikcio/docker-sandboxing.git#dir=mixins-v3/opencode-anthropic-api   # Anthropic API key
```

Works on its own: the provider config is merged straight into the global
`${XDG_CONFIG_HOME:-$HOME/.config}/opencode/opencode.json(c)` (created if
missing) at sandbox creation, so it composes with the `opencode` mixin
but also works when opencode was installed by any other means.

## How it works

- **Credential.** Declares `ANTHROPIC_API_KEY` (required) with
  `proxyManaged: true`. The sandbox only sees a placeholder; the proxy
  injects the real `x-api-key: <key>` header on requests to
  `api.anthropic.com`.
- **Provider config.** The install hook merges
  `"enabled_providers": ["anthropic"]` into the global
  `${XDG_CONFIG_HOME:-$HOME/.config}/opencode/opencode.json(c)` (creating
  it if missing) at sandbox creation. It is idempotent and never touches
  keys owned by other mixins.

## Runtime egress

| Domain | Why |
| ------ | --- |
| `api.anthropic.com` | Anthropic API (auth injected by the proxy) |
