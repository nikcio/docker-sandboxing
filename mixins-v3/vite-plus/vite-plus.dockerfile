# syntax=docker/dockerfile:1
FROM debian:trixie-slim AS build

ARG VITE_PLUS_VERSION_ARG=latest

RUN set -e; \
    install -m 0755 -d /var/lib/apt/sbx-install-lists; \
    export DEBIAN_FRONTEND=noninteractive; \
    { apt-get -o Dir::State::lists=/var/lib/apt/sbx-install-lists update -qq || true; }; \
    apt-get -o Dir::State::lists=/var/lib/apt/sbx-install-lists install -y -qq --no-install-recommends ca-certificates curl libatomic1 tar gzip xz-utils; \
    rm -rf /var/lib/apt/sbx-install-lists; \
    VP_VER="${VITE_PLUS_VERSION_ARG}"; \
    case "${VP_VER}" in ""|latest) VP_VER="latest" ;; v*) VP_VER="${VP_VER#v}" ;; esac; \
    # Install via the official vite.plus installer (verifies npm provenance and
    # SHA-512 integrity) directly into /opt/vite-plus because Vite+ embeds
    # VP_HOME paths in its generated shims and env scripts. Raw GitHub release
    # tarballs fail to run `vp --version` without completing this setup step.
    # Only vp, vpx, and vpr are symlinked into /usr/local/bin below so Vite+'s
    # package-manager and node shims do not shadow dedicated mixins.
    env VP_HOME=/opt/vite-plus VP_NODE_MANAGER=no VP_VERSION="${VP_VER}" bash -c 'curl -fsSL https://vite.plus | bash'; \
    install -m 0755 -d /out/usr/local/bin; \
    # Minimal bases (e.g. sbx/shell) omit libatomic.so.1, which Vite+-fetched
    # Node.js 26+ binaries dynamically link (same workaround as playwright).
    cp -a --parents /usr/lib/*/libatomic.so.1* /out/; \
    ln -s /opt/vite-plus/bin/vp /out/usr/local/bin/vp; \
    ln -s /opt/vite-plus/bin/vpx /out/usr/local/bin/vpx; \
    ln -s /opt/vite-plus/bin/vpr /out/usr/local/bin/vpr; \
    VP_HOME=/opt/vite-plus /out/usr/local/bin/vp --version; \
    # Normalize permissions after running vp --version, which writes
    # js_runtime/node/index_cache.json with mode 0600.
    chmod -R a+rX /opt/vite-plus

FROM scratch
# Owned by the agent user (matches the rust mixin) so runtime cache updates
# and on-demand Node.js/package-manager fetches succeed without EACCES.
COPY --from=build --chown=1000:1000 /opt/vite-plus /opt/vite-plus
COPY --from=build /out/ /

ENV VP_HOME=/opt/vite-plus
