# agent-tools (v3)

Common CLI utilities for coding agents baked into the mixin layer at image
build: `fd`, `delta`, `just`, `hyperfine`, `git-lfs`, `tokei`, `sqlite3`,
`rsync`, `file`, and `bc`.

## Build / use

```bash
docker buildx build -f mixins-v3/agent-tools/agent-tools.yaml -t my/agent-tools-mixin:dev mixins-v3/agent-tools/
sbx run <agent> . --kit ./mixins-v3/agent-tools
```

In a project's `sbxenv.yaml`, add the mixin to the `kits:` list (pin
`&ref=<tag>` to a release, as the [examples](../../examples) do):

```yaml
kits:
  - git+https://github.com/nikcio/docker-sandboxing.git#dir=mixins-v3/agent-tools
```

## Build args

| Arg | Default | Description |
| --- | ------- | ----------- |
| `fdVersion` | `latest` | `sharkdp/fd` release (`latest` or version with optional `v`) |
| `deltaVersion` | `latest` | `dandavison/delta` release (`latest` or version with optional `v`) |
| `justVersion` | `latest` | `casey/just` release (`latest` or version with optional `v`) |
| `hyperfineVersion` | `latest` | `sharkdp/hyperfine` release (`latest` or version with optional `v`) |
| `gitLfsVersion` | `latest` | `git-lfs/git-lfs` release (`latest` or version with optional `v`) |
| `tokeiVersion` | `""` | `tokei` apt package version (empty installs latest) |
| `sqlite3Version` | `""` | `sqlite3` apt package version (empty installs latest) |
| `rsyncVersion` | `""` | `rsync` apt package version (empty installs latest) |
| `fileVersion` | `""` | `file` apt package version (empty installs latest) |
| `bcVersion` | `""` | `bc` apt package version (empty installs latest) |

## How it works

- `fd`, `delta`, `just`, `hyperfine`, and `git-lfs` are downloaded from their
  upstream GitHub releases at build time (resolving `latest` via the
  `/releases/latest` HTTP redirect to avoid GitHub API rate limits). Because
  `dandavison/delta` publishes no `aarch64` musl tarball, `arm64` builds use
  its `gnu` archive.
- `tokei`, `sqlite3`, `rsync`, `file`, and `bc` are installed from
  `debian:trixie-slim` alongside `/usr/lib/file`, `/usr/share/file`, and
  `/usr/share/misc/magic.mgc` for `file`. Their non-glibc shared-library
  closure is staged into `/opt/agent-tools/lib/` with `patchelf` rewriting
  `RUNPATH` (`$ORIGIN` on libraries, `/opt/agent-tools/lib` on binaries) so
  every tool runs without setting `LD_LIBRARY_PATH`.

## Runtime egress

None required by the local tools themselves. Remote `git-lfs` transfers use
the egress rules from your Git hosting mixin (for example `github-cli`).
