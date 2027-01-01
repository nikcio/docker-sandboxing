# vite-plus (v3)

The [Vite+](https://viteplus.dev) CLI (`vp`, `vpx`, `vpr`) baked into the mixin
layer at image build.

## Build / use

```bash
docker buildx build -f mixins-v3/vite-plus/vite-plus.yaml -t my/vite-plus-mixin:dev mixins-v3/vite-plus/
sbx run <agent> . --kit ./mixins-v3/vite-plus
```

In a project's `sbxenv.yaml`, add the mixin to the `kits:` list (pin
`&ref=<tag>` to a release, as the [examples](../../examples) do):

```yaml
kits:
  - git+https://github.com/nikcio/docker-sandboxing.git#dir=mixins-v3/vite-plus
```

## Build args

| Arg | Default | Description |
| --- | ------- | ----------- |
| `vitePlusVersion` | `latest` | Vite+ release version (`latest` or a version with an optional leading `v`) |

Args resolve when the image builds; pass them with an `args:` entry on
the mixin's `kits:` line.

## How it works

- At image build, the official `https://vite.plus` installer runs with
  `VP_HOME=/opt/vite-plus` and `VP_NODE_MANAGER=no` (verifying npm provenance
  and SHA-512 integrity). Vite+ embeds `VP_HOME` paths at install time, and raw
  GitHub release tarballs cannot run `vp --version` without completing this
  setup step.
- `/opt/vite-plus` is normalized with `chmod -R a+rX` (after running
  `vp --version`, which writes `js_runtime/node/index_cache.json` with mode
  `0600`) and owned by `1000:1000` (`agent`) so runtime cache updates and
  on-demand Node.js/package-manager fetches succeed without permission errors.
- `/usr/local/bin/{vp,vpx,vpr}` symlink into `/opt/vite-plus/bin/`, and image
  `ENV VP_HOME=/opt/vite-plus` exposes the installation to both login and
  non-login shells. `libatomic.so.1` is copied into `/usr/lib/*/` so
  Vite+-fetched Node.js 26+ runtimes work on minimal base images. Vite+'s
  `node`, `npm`, `pnpm`, `yarn`, and `bun` shims under `/opt/vite-plus/bin`
  and `/opt/vite-plus/fallback-bin` are left off `PATH` so dedicated `node` and
  `bun` mixins take precedence.

## Runtime egress

| Domain | Why |
| ------ | --- |
| `registry.npmjs.org`, `*.npmjs.org` | npm package downloads and Vite+ packages |
| `viteplus.dev`, `vite.plus` | Documentation, installer, and metadata |
| `nodejs.org` | On-demand Node.js runtime downloads when no system `node` is present (e.g. `vpr`) |
| `github.com`, `objects.githubusercontent.com` | GitHub-hosted dependencies and release downloads |

No install-phase grant: Vite+ is baked at build.
