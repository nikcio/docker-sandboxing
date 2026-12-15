# opencode-google-ai (v3)

Google AI Ultra model provider for OpenCode: a lifecycle startup hook that
enables the `google-ai-plan` provider in the global opencode config, plus
the egress the Google sign-in and Gemini inference need. No API key is
required when you have a Google AI Ultra plan.

Declaration-only: no image content, no build args, nothing to build.

## Build / use

Point a sandbox at the mixin directory (`sbx` composes it at create):

```bash
sbx run <agent> . --kit ./mixins-v3/opencode-google-ai
```

In a project's `sbxenv.yaml`, add it to the `kits:` list (pin `&ref=<tag>`
to a release, as the examples do):

```yaml
kits:
  - git+https://github.com/nikcio/docker-sandboxing.git#dir=mixins-v3/opencode-google-ai   # Google AI Ultra
```

Works on its own: the provider config is merged straight into the global
`~/.config/opencode/opencode.json(c)` (created if missing) at every start,
so it composes with the `opencode` mixin but also works when opencode was
installed by any other means.

Use either this mixin or
[`opencode-google-gemini-api`](../opencode-google-gemini-api/README.md) for
Google, not both: the API-key mixin's proxy injection targets the same
`generativelanguage.googleapis.com` host as AI Ultra inference. Both mixins
provide `io.github.nikcio/opencode-google`, so `sbx` rejects composing them
together.

## How it works

- **Sign-in.** Inside the TUI run `/connect` and choose **Google AI Ultra
  plan**, then sign in with Google. Because sign-in uses a localhost OAuth
  callback that the host browser cannot reach inside the sandbox VM, copy
  the final `http://127.0.0.1:...` redirect URL from your browser's address
  bar and paste it into `/connect`. The token stays inside the sandbox VM.
- **Provider config.** The startup hook merges
  `"enabled_providers": ["google-ai-plan"]` into the global
  `~/.config/opencode/opencode.json(c)` (creating it if missing) at every
  start. It is idempotent and never touches keys owned by other mixins.

## Runtime egress

| Domain | Why |
| ------ | --- |
| `accounts.google.com` | Google OAuth sign-in |
| `oauth2.googleapis.com` | Token exchange, refresh, and revoke |
| `generativelanguage.googleapis.com` | Gemini inference on the AI Ultra plan |
