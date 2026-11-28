# antigravity (v3)

Network rules so the Google Antigravity app/IDE can remote-connect to the
sandbox over SSH: the remote server install, the agent backend, and the
extension marketplace.

Declaration-only: no image content, no build args.

## Build / use

```bash
docker buildx build -f mixins-v3/antigravity/antigravity.yaml -t my/antigravity-mixin:dev mixins-v3/antigravity/
sbx run <agent> . --kit ./mixins-v3/antigravity   # or the published image reference
```

Or add it to the `kits:` list in your project's `sbxenv.yaml` (pin `&ref=<tag>` to a release, as the examples do):

```yaml
kits:
  - git+https://github.com/nikcio/docker-sandboxing.git#dir=mixins-v3/antigravity&ref=v3.1.3   # Antigravity remote connection
```

## Connecting the Antigravity app

1. Enable SSH access on the host: `sbx setup ssh` (see the
   [editor integrations guide](https://docs.docker.com/ai/sandboxes/integrations/)).
2. Create the sandbox (e.g. `sbx create --name demo shell .` or `sbx env run`).
3. In the Antigravity app/IDE, connect to the host `demo.sbx` (Remote-SSH:
   **Connect to Host...**, enter the hostname). The first connection
   downloads the Antigravity remote server into the sandbox, which needs
   the egress this mixin grants.

A model provider credential for the agent must be configured in Docker
Sandboxes on the host; the SSH connection does not supply it.

## How it works

The sandbox network policy is deny by default, so the remote server
download fails (reconnect loop / timeout) and the Antigravity agent cannot
answer until its hosts are allowed. This mixin grants the hosts at
runtime. Nothing is baked into the image and nothing runs inside the
sandbox at create time: the SSH connection terminates at the Docker
Sandboxes daemon, and the Antigravity remote server downloads itself into
the sandbox on first connect.

## Runtime egress

| Domain | Why |
| ------ | --- |
| `edgedl.me.gvt1.com` | Antigravity remote server + language server downloads (first connect + updates), CLI binaries |
| `cloudcode-pa.googleapis.com` | Agent backend — default endpoint of the bundled Antigravity extension (the extension host runs inside the sandbox on a remote connection) |
| `feedback-pa.googleapis.com`, `firebaselogging-pa.googleapis.com`, `csp.withgoogle.com` | Feedback + telemetry endpoints of the bundled extension |
| `open-vsx.org` | Extension marketplace (`product.json` `extensionsGallery`); workspace extensions install inside the sandbox |
| `storage.googleapis.com` | `antigravity-public` artifacts (app/CLI downloads served from Google Cloud Storage) |
| `antigravity.google` | CLI install script + docs, for installing the Antigravity CLI inside the sandbox |
| `antigravity-cli-auto-updater-974169037036.us-central1.run.app` | The Antigravity CLI's auto-updater (Cloud Run) |

## Notes

- `storage.googleapis.com` is the generic Google Cloud Storage host — it
  cannot be scoped to the `antigravity-public` bucket path, so the grant
  covers other buckets too.
- If a blocked host shows up in `sbx policy log` (e.g. a new backend or
  updater host in a future Antigravity release), add it to
  `antigravity.yaml` — see [troubleshooting.md](../../docs/troubleshooting.md).
