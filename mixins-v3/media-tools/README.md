# media-tools (v3)

Media processing CLI tools baked into the mixin layer at image build: `ffmpeg`,
`ffprobe`, and ImageMagick 7 (`magick`, `identify`).

## Build / use

```bash
docker buildx build -f mixins-v3/media-tools/media-tools.yaml -t my/media-tools-mixin:dev mixins-v3/media-tools/
sbx run <agent> . --kit ./mixins-v3/media-tools
```

In a project's `sbxenv.yaml`, add the mixin to the `kits:` list (pin
`&ref=<tag>` to a release, as the [examples](../../examples) do):

```yaml
kits:
  - git+https://github.com/nikcio/docker-sandboxing.git#dir=mixins-v3/media-tools
```

## Build args

| Arg | Default | Description |
| --- | ------- | ----------- |
| `ffmpegVersion` | `""` | `ffmpeg` apt package version (empty installs latest) |
| `imagemagickVersion` | `""` | `imagemagick` apt package version (empty installs latest) |

## How it works

- Installs `ffmpeg` and `imagemagick` from `debian:trixie-slim`, dereferencing
  `/etc/alternatives` symlinks into `/usr/local/bin/{ffmpeg,ffprobe,magick,identify}`.
- Preserves `/etc/ImageMagick-7`, `/usr/lib/*/ImageMagick-7*`, and
  `/usr/share/ImageMagick-7` at their compiled-in paths so ImageMagick finds
  its config and coder modules without extra environment variables.
- Copies the complete non-glibc shared-library closure across all four binaries
  and every ImageMagick coder `.so` into `/opt/media-tools/lib/`, rewriting
  `RUNPATH` with `patchelf` (`$ORIGIN` on libraries, `/opt/media-tools/lib` on
  binaries and coder modules) so `LD_LIBRARY_PATH` stays unset.

## Runtime egress

None required.
