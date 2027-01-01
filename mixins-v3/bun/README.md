# bun (v3)

The [Bun](https://bun.sh) JavaScript/TypeScript runtime, bundler, test runner,
and package manager (`bun`, `bunx`) baked into the mixin layer at image build.

## Build / use

```bash
docker buildx build -f mixins-v3/bun/bun.yaml -t my/bun-mixin:dev mixins-v3/bun/
sbx run <agent> . --kit ./mixins-v3/bun
```

In a project's `sbxenv.yaml`, add the mixin to the `kits:` list (pin
`&ref=<tag>` to a release, as the [examples](../../examples) do):

```yaml
kits:
  - git+https://github.com/nikcio/docker-sandboxing.git#dir=mixins-v3/bun
```

## Build args

| Arg | Default | Description |
| --- | ------- | ----------- |
| `bunVersion` | `latest` | Official `oven/bun` image tag (`latest`, `1`, `1.5`, or `1.5.0`) |

## How it works

- The build stage uses the official multi-arch `oven/bun:<version>` image and
  copies `/usr/local/bin/bun` plus the `/usr/local/bin/bunx` symlink into
  `FROM scratch`. This binary dynamically links only core glibc libraries and
  runs directly on Debian/Ubuntu sandbox bases.
- `BUN_INSTALL` is left unset so `bun install -g` writes under `$HOME/.bun`
  (agent-writable) instead of a root-owned `/opt` directory. The mixin adds
  `/home/agent/.bun/bin` via image `ENV PATH` (for non-login shells) and
  `/etc/profile.d/sbx-v3-bun.sh` (for login shells with a custom `$HOME`)
  without claiming any `/home/agent` path in the layer.

## Runtime egress

| Domain | Why |
| ------ | --- |
| `registry.npmjs.org`, `*.npmjs.org` | npm package installs (`bun install`, `bun add`, `bunx`) |
| `bun.sh` | Bun documentation and upgrade endpoints |
| `github.com`, `objects.githubusercontent.com` | GitHub-hosted dependencies and release downloads |

No install-phase grant: Bun is baked at build.
