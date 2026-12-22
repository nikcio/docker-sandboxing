# dotnet (v3)

.NET SDK baked into the mixin layer at image build (official install
script, independent of the base's distro channel), with NuGet egress.

## Build / use

Add the mixin to the `kits:` list in your project's `sbxenv.yaml` (pin
`&ref=<tag>` to a release, as the [examples](../../examples) do):

```yaml
kits:
  - git+https://github.com/nikcio/docker-sandboxing.git#dir=mixins-v3/dotnet   # .NET / NuGet
```

For local development, point `--kit` at the directory instead —
`sbx run <agent> . --kit ./mixins-v3/dotnet` — or build the image yourself:

```bash
docker buildx build -f mixins-v3/dotnet/dotnet.yaml -t my/dotnet-mixin:dev mixins-v3/dotnet/
```

## Build args

| Arg | Default | Description |
| --- | ------- | ----------- |
| `dotnetVersion` | `10.0` | .NET SDK version — an official `sdk` image tag (`10.0` = current LTS channel, `latest`, or a full SDK version) |

## How it works

- The build stage is the official multi-arch
  `mcr.microsoft.com/dotnet/sdk:<version>` image: BuildKit resolves the
  amd64/arm64/... variant for every target platform, so there is no
  install script or release-metadata scraping. The SDK tree ships in the
  layer under `/opt/dotnet` (not the image's `/usr/share/dotnet`: a
  mixin's layers are an overlay on an unknown base, and a distro-SDK base
  may already own the canonical path), with `dotnet` symlinked onto
  `/usr/local/bin` and `/opt/dotnet/tools` added to `PATH` so global
  tools resolve. The version resolves the pinned tag (default `10.0`) at
  build, so the image is a snapshot: rebuild to update it.
- Image environment sets `DOTNET_ROOT=/opt/dotnet`, appends
  `/opt/dotnet/tools` and `/home/agent/.dotnet/tools` to `PATH` (with a
  `/etc/profile.d/` fallback for custom `$HOME`), opts out of telemetry
  (`DOTNET_CLI_TELEMETRY_OPTOUT`, `DOTNET_NOLOGO`), skips the first-run
  ASP.NET developer-certificate generation
  (`DOTNET_GENERATE_ASPNET_CERTIFICATE=false`), and stops NuGet
  extracting XML doc files during restore (`NUGET_XMLDOC_MODE=skip`), so
  both login and non-login shells get the same environment and
  `dotnet tool install -g` binaries resolve on `PATH`.

## Runtime egress

`nuget.org` + wildcard, `*.microsoft.com`, `*.dotnet.microsoft.com`
(SDK download CDN). No install-phase grant: the SDK is baked at build.
