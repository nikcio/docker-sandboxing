# syntax=docker/dockerfile:1

# Same build stage as the dotnet mixin: the official multi-arch SDK image.
ARG DOTNET_VERSION_ARG=10.0
FROM mcr.microsoft.com/dotnet/sdk:${DOTNET_VERSION_ARG} AS build

ARG CODEGEN_VERSION_ARG=latest

RUN set -e; \
    export DOTNET_CLI_TELEMETRY_OPTOUT=1 DOTNET_NOLOGO=1 \
           DOTNET_GENERATE_ASPNET_CERTIFICATE=false NUGET_XMLDOC_MODE=skip; \
    CG_SPEC="${CODEGEN_VERSION_ARG}"; \
    if [ "${CG_SPEC}" != "latest" ]; then CG_SPEC="--version ${CG_SPEC}"; else CG_SPEC=""; fi; \
    dotnet tool install --global Nikcio.OpenApiCodeGen ${CG_SPEC}; \
    install -m 0755 -d /out/opt /out/usr/local/bin; \
    # The SDK root ships under /opt (not /usr/share/dotnet, the image
    # layout): a mixin's layers are an overlay on an unknown base, and a
    # distro-SDK base may already own the canonical path.
    cp -a /usr/share/dotnet /out/opt/dotnet; \
    # The muxer link stays a symlink: the dotnet host resolves hostfxr
    # through the realpath of its own executable, so a dereferenced copy
    # cannot find /opt/dotnet's hostfxr.
    ln -s /opt/dotnet/dotnet /out/usr/local/bin/dotnet; \
    install -m 0755 -d /out/opt/dotnet/tools; \
    # Ship ICU from the SDK stage: the sandbox base may not have libicu
    # installed, and .NET aborts at startup without it unless invariant mode
    # is forced. --parents keeps the triplet-specific directory.
    cp -a --parents /usr/lib/*/libicu*.so.* /out/; \
    cp -a /root/.dotnet /out/opt/agent-dotnet-tools; \
    dotnet tool list --global | grep -i Nikcio.OpenApiCodeGen

FROM scratch
COPY --from=build /out/ /

COPY <<'EOF' /etc/profile.d/sbx-v3-openapi-codegen.sh
export DOTNET_ROOT=/opt/dotnet
export PATH=$PATH:/opt/dotnet/tools:/opt/agent-dotnet-tools/tools
export DOTNET_CLI_TELEMETRY_OPTOUT=1
export DOTNET_NOLOGO=1
export DOTNET_GENERATE_ASPNET_CERTIFICATE=false
export NUGET_XMLDOC_MODE=skip
EOF

ENV DOTNET_CLI_TELEMETRY_OPTOUT=1 \
    DOTNET_NOLOGO=1 \
    DOTNET_GENERATE_ASPNET_CERTIFICATE=false \
    NUGET_XMLDOC_MODE=skip
