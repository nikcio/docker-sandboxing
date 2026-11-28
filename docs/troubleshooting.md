# Troubleshooting

## A download fails inside the sandbox

The network policy is deny by default; the host is probably not allowed. Check what was blocked, then allow it in the owning mixin:

```bash
sbx policy log          # on your host, shows blocked hosts
```

Add the host to the mixin's `runtime.allow` list (the `network-policy` capability) in `mixins-v3/<area>/<area>.yaml`, then recreate the sandbox (kit changes never apply to running sandboxes):

```bash
sbx rm <sandbox-name>
sbx env run
```

## Git push fails with auth errors

GitHub auth is not configured for this sandbox. Store a fine-grained PAT on your host (see [github-pat.md](github-pat.md)); it takes effect immediately, no restart needed. Cloning public repos (read-only) and git over SSH keep working without a token, but pushing over HTTPS never does.

## GitHub Copilot sign-in fails

Copilot signs in with the OAuth device flow (`/connect` in the TUI, see [copilot-setup.md](copilot-setup.md)). If it fails while a GitHub PAT is stored for the sandbox, the PAT injection into `github.com`/`api.github.com` requests can override opencode's own Copilot auth headers. Remove the stored PAT (`sbx secret rm github`), sign in again, and re-store the PAT only if git push still works.

## The agent uses the wrong model

Model providers are mixins (`opencode-zeldoc`, `opencode-copilot`); each merges its provider config into the global opencode config at start, see [mixins.md](mixins.md). The default model comes from your project-level `opencode.jsonc` (`"model": "<provider>/<model>"`). Set it there, or switch per session with `/models`. Provider changes only apply to new sandboxes: recreate with `sbx rm <name>` + `sbx env run`.

## The sandbox refuses to start (.env files)

The workspace must not contain `.env` files (secrets stay out of the sandbox):

- **Direct mode** (default): the sandbox refuses to start. Delete the `.env` file(s) in your project on the host, then recreate.
- **Clone mode** (`clone: true`): the sandbox deletes them from its local copy and warns after a 5-second pause.

## My changes to a kit/mixin are not picked up

Kit/mixin spec changes apply only to new sandboxes. Recreate with `sbx rm <name>` + `sbx env run`.

## A `#dir=mixins/` kit line fails to resolve

The deprecated v2 mixin tree was removed from this repo. Point the `kits:` line at the v3 tree — the mixin name and the `&ref=` pin stay the same; see [migrating-from-v2-kits.md](migrating-from-v2-kits.md). Recreate the sandbox after the change (`sbx rm <name>` + `sbx env run`).

## The agent's dev server is not reachable from my host

Publish the port in your `sbxenv.yaml`:

```yaml
ports:
  - sandbox: 3000
    host: 3000
```

Services inside the sandbox must listen on `0.0.0.0` (not `127.0.0.1`).

To reach a service running on your host from inside the sandbox, use `host.docker.internal` (e.g. `curl http://host.docker.internal:3000`).
