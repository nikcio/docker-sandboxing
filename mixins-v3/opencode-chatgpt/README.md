# opencode-chatgpt (v3)

ChatGPT (OpenAI) model provider for OpenCode: a lifecycle startup hook that
enables the `openai` provider in the global opencode config, plus the egress
the ChatGPT sign-in and Codex inference need. No API key is required; usage
counts against your ChatGPT Plus/Pro plan.

Declaration-only: no image content, no build args, nothing to build.

## Build / use

Point a sandbox at the mixin directory (`sbx` composes it at create):

```bash
sbx run <agent> . --kit ./mixins-v3/opencode-chatgpt
```

In a project's `sbxenv.yaml`, add it to the `kits:` list (pin `&ref=<tag>`
to a release, as the examples do):

```yaml
kits:
  - git+https://github.com/nikcio/docker-sandboxing.git#dir=mixins-v3/opencode-chatgpt   # ChatGPT sign-in
```

Works on its own: the provider config is merged straight into the global
`~/.config/opencode/opencode.json(c)` (created if missing) at every start,
so it composes with the `opencode` mixin but also works when opencode was
installed by any other means.

Use either this mixin or [`opencode-openai-api`](../opencode-openai-api/README.md)
for OpenAI, not both: the API-key mixin's proxy injection targets the same
`api.openai.com` host as ChatGPT's model discovery. Both mixins provide
`io.github.nikcio/opencode-openai`, so `sbx` rejects composing them together.

## How it works

- **Sign-in.** Inside the TUI run `/connect` and choose **OpenAI**, then
  sign in with ChatGPT. Because sign-in uses a localhost OAuth callback
  that the host browser cannot reach inside the sandbox VM, copy the final
  `http://127.0.0.1:...` redirect URL from your browser's address bar and
  paste it into `/connect`. The token stays inside the sandbox VM.
- **Provider config.** The startup hook merges
  `"enabled_providers": ["openai"]` into the global
  `~/.config/opencode/opencode.json(c)` (creating it if missing) at every
  start. It is idempotent and never touches keys owned by other mixins.

## Runtime egress

| Domain | Why |
| ------ | --- |
| `auth.openai.com` | ChatGPT OAuth sign-in and token refresh |
| `api.openai.com` | Account model discovery |
| `chatgpt.com` | Codex/ChatGPT inference endpoint |
