# syntax=docker/dockerfile:1

# The official .NET SDK image is multi-arch: BuildKit resolves the variant
# matching every target platform. `10.0` is the current LTS channel;
# `latest` tracks the newest release, a pin (`10.0.101`) that exact SDK.
ARG DOTNET_VERSION_ARG=10.0
FROM mcr.microsoft.com/dotnet/sdk:${DOTNET_VERSION_ARG} AS build

RUN set -e; \
    install -m 0755 -d /out/opt /out/usr/local/bin; \
    # The SDK root ships under /opt (not /usr/share/dotnet, the image
    # layout): a mixin's layers are an overlay on an unknown base, and a
    # distro-SDK base may already own the canonical path.
    cp -a /usr/share/dotnet /out/opt/dotnet; \
    # The muxer link stays a symlink: the dotnet host resolves hostfxr
    # through the realpath of its own executable and ignores DOTNET_ROOT
    # for that lookup, so a dereferenced copy under /usr/local/bin dies
    # with "[/usr/local/bin/host/fxr] does not exist".
    ln -s /opt/dotnet/dotnet /out/usr/local/bin/dotnet; \
    install -m 0755 -d /out/opt/dotnet/tools; \
    # Ship ICU from the SDK stage: the sandbox base may not have libicu
    # installed, and .NET aborts at startup without it unless invariant mode
    # is forced. --parents keeps the triplet-specific directory.
    cp -a --parents /usr/lib/*/libicu*.so.* /out/; \
    DOTNET_CLI_TELEMETRY_OPTOUT=1 DOTNET_NOLOGO=1 dotnet --version

FROM scratch
COPY --from=build /out/ /

COPY <<'EOF' /etc/profile.d/sbx-v3-dotnet.sh
export DOTNET_ROOT=/opt/dotnet
export PATH=$PATH:/opt/dotnet/tools
export DOTNET_CLI_TELEMETRY_OPTOUT=1
export DOTNET_NOLOGO=1
# The v2 mixin exported both on every install path; both affect runtime:
# the first-run ASP.NET developer-certificate generation, and NuGet
# extracting XML doc files during restore. Matches the
# nikcio-openapi-codegen v3 port.
export DOTNET_GENERATE_ASPNET_CERTIFICATE=false
export NUGET_XMLDOC_MODE=skip
EOF

ENV DOTNET_CLI_TELEMETRY_OPTOUT=1 \
    DOTNET_NOLOGO=1 \
    DOTNET_GENERATE_ASPNET_CERTIFICATE=false \
    NUGET_XMLDOC_MODE=skip
