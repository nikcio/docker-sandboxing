# opencode-openrouter (v3)

OpenRouter model provider for OpenCode: proxy-managed API key
(`com.docker.sandbox/credential@1`, `service: openrouter`), the provider
config merge as a lifecycle install hook, and the OpenRouter egress.

Declaration-only: no image content, no build args, nothing to build. The
credential is required and registered host-side with
`sbx secret set openrouter`.

## Build / use

Point a sandbox at the mixin directory (`sbx` composes it at create):

```bash
sbx run <agent> . --kit ./mixins-v3/opencode-openrouter
```

In a project's `sbxenv.yaml`, add it to the `kits:` list (pin `&ref=<tag>`
to a release, as the examples do):

```yaml
kits:
  - git+https://github.com/nikcio/docker-sandboxing.git#dir=mixins-v3/opencode-openrouter   # OpenRouter API key
```

Works on its own: the provider config is merged straight into the global
`${XDG_CONFIG_HOME:-$HOME/.config}/opencode/opencode.json(c)` (created if
missing) at sandbox creation, so it composes with the `opencode` mixin
but also works when opencode was installed by any other means.

## How it works

- **Credential.** Declares `OPENROUTER_API_KEY` (required) with
  `proxyManaged: true`. The sandbox only sees a placeholder; the proxy
  injects the real `Authorization: Bearer <key>` header on requests to
  `openrouter.ai`.
- **Provider config.** The install hook merges
  `"enabled_providers": ["openrouter"]` into the global
  `${XDG_CONFIG_HOME:-$HOME/.config}/opencode/opencode.json(c)` (creating
  it if missing) at sandbox creation. It is idempotent and never touches
  keys owned by other mixins.

## Runtime egress

| Domain | Why |
| ------ | --- |
| `openrouter.ai` | OpenRouter API (auth injected by the proxy) |
