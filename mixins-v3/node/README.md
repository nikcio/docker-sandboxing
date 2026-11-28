# node (v3)

Node.js toolchain (Node + pnpm, from the official multi-arch Node image)
baked into the mixin layer at image build, with the npm ecosystem egress.

## Build / use

Add the mixin to the `kits:` list in your project's `sbxenv.yaml` (pin
`&ref=<tag>` to a release, as the [examples](../../examples) do):

```yaml
kits:
  - git+https://github.com/nikcio/docker-sandboxing.git#dir=mixins-v3/node   # node / npm / pnpm
```

For local development, point `--kit` at the directory instead —
`sbx run <agent> . --kit ./mixins-v3/node` — or build the image yourself:

```bash
docker buildx build -f mixins-v3/node/node.yaml -t my/node-mixin:dev mixins-v3/node/
```

## Build args

| Arg | Default | Description |
| --- | ------- | ----------- |
| `nodeVersion` | `lts` | Node.js version — an official Node image tag (`lts`, `current`, a major like `22`, or a full version) |
| `pnpmVersion` | `latest` | PNPM version |

## How it works

- The build stage is the official `node:<version>-bookworm-slim` image,
  which is multi-arch: BuildKit resolves the amd64/arm64/... variant for
  every target platform, so there is no per-arch download or version
  manager involved. pnpm is installed globally on top, and the whole
  `/usr/local` tree (binaries, npm/npx/corepack launchers, node_modules)
  plus `libatomic.so.1` (which the arm64 node build links against) is
  staged to `/usr/local/bin` and `/usr/local/lib` in the final layer.
- No version manager ships: `nvm` is gone, so Node versions are fixed at
  build time. The versions resolve the pinned tag (default `lts`) at
  build, so the image is a snapshot: rebuild (or pin via the build args)
  to update it. Every sandbox composed with the mixin starts with the
  toolchain present — no create-time install and no egress needed for it.
- **pnpm version gate.** `PNPM_CONFIG_MINIMUM_RELEASE_AGE=1440` ships as
  image environment: pnpm refuses versions published less than 24h ago,
  guarding against freshly published compromised packages.

## Runtime egress

`registry.npmjs.org` + wildcards, `npmjs.com` + wildcard, `pnpm.io`
(docs and settings reference; pnpm's own errors point here). No
install-phase grant: the toolchain is baked at build.
