# syntax=docker/dockerfile:1

# Throwaway build stage using the official multi-arch .NET SDK image solely
# to install the tool; the runtime .NET SDK comes from the required `dotnet`
# mixin.
FROM mcr.microsoft.com/dotnet/sdk:latest AS build

ARG CODEGEN_VERSION_ARG=latest

RUN set -e; \
    export DOTNET_CLI_TELEMETRY_OPTOUT=1 DOTNET_NOLOGO=1 \
           DOTNET_GENERATE_ASPNET_CERTIFICATE=false NUGET_XMLDOC_MODE=skip; \
    CG_SPEC="${CODEGEN_VERSION_ARG}"; \
    if [ "${CG_SPEC}" != "latest" ]; then CG_SPEC="--version ${CG_SPEC}"; else CG_SPEC=""; fi; \
    dotnet tool install --allow-roll-forward --tool-path /out/opt/agent-dotnet-tools Nikcio.OpenApiCodeGen ${CG_SPEC}; \
    dotnet tool list --tool-path /out/opt/agent-dotnet-tools | grep -i Nikcio.OpenApiCodeGen

FROM scratch
COPY --from=build /out/ /

ENV PATH=/opt/agent-dotnet-tools
