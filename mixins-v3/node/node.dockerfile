# syntax=docker/dockerfile:1

# The official Node image is multi-arch: BuildKit resolves the variant
# matching every target platform, so there is no per-arch download logic.
# `lts` tracks the newest LTS line; a version pin (`20`, `22.11`, `24.1.0`)
# selects that Node tag instead.
ARG NODE_VERSION_ARG=lts
FROM node:${NODE_VERSION_ARG}-bookworm-slim AS build

ARG PNPM_VERSION_ARG=latest

RUN set -e; \
    npm install -g "pnpm@${PNPM_VERSION_ARG}"; \
    install -m 0755 -d /out/usr/local; \
    cp -a /usr/local/bin /usr/local/lib /out/usr/local/; \
    # The node linux-arm64 build links against libatomic.so.1, which the
    # slim base may lack. --parents keeps the triplet-specific directory
    # (x86_64-linux-gnu vs aarch64-linux-gnu), so one COPY serves both.
    cp -a --parents /usr/lib/*/libatomic.so.1* /out/; \
    node --version; \
    pnpm --version

FROM scratch
COPY --from=build /out/ /

# pnpm refuses versions published less than 24h ago, guarding against
# freshly published compromised packages.
ENV PNPM_CONFIG_MINIMUM_RELEASE_AGE=1440
