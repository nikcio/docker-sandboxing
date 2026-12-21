# syntax=docker/dockerfile:1
FROM debian:bookworm-slim AS build

ARG OPENCODE_VERSION_ARG

RUN set -e; \
    install -m 0755 -d /var/lib/apt/sbx-install-lists; \
    export DEBIAN_FRONTEND=noninteractive; \
    { apt-get -o Dir::State::lists=/var/lib/apt/sbx-install-lists update -qq || true; }; \
    apt-get -o Dir::State::lists=/var/lib/apt/sbx-install-lists install -y -qq --no-install-recommends ca-certificates curl; \
    rm -rf /var/lib/apt/sbx-install-lists; \
    # The OpenCode install tree lives under /opt (not the agent home): a
    # mixin's layers are an overlay on an unknown base, so its content must
    # not claim /home/agent paths the base or the agent user owns.
    install -d -m 0755 /opt/opencode-home/.opencode; \
    OC_VERSION="${OPENCODE_VERSION_ARG}"; \
    OC_INSTALL_ARGS=""; \
    if [ -n "${OC_VERSION}" ]; then OC_INSTALL_ARGS="--version ${OC_VERSION}"; fi; \
    curl -fsSL https://opencode.ai/v2/install | env HOME=/opt/opencode-home bash -s -- ${OC_INSTALL_ARGS}; \
    ln -sf /opt/opencode-home/.opencode/bin/opencode /usr/local/bin/opencode; \
    opencode --version

FROM scratch

COPY --from=build /opt/opencode-home /opt/opencode-home
COPY --from=build /usr/local/bin/opencode /usr/local/bin/opencode

# OpenCode's env var is a disable flag (1/true hides free models), while the
# mixin exposes an opt-in freeModels arg; map false -> 1 and true -> 0.
ARG OPENCODE_FREE_MODELS_ARG=false
ARG OPENCODE_DISABLE_FREE_MODELS_ARG=${OPENCODE_FREE_MODELS_ARG/false/1}

# Keep the locale settings the v2 mixin exported: C.UTF-8 is always
# present on glibc (no locale-gen needed); without it man-db's profile
# script prints "manpath: can't set the locale" on every shell start (the
# template images ship no locale env). XDG_DATA_HOME/XDG_CACHE_HOME are
# deliberately NOT pointed at the baked tree: it is root-owned (the
# build stage has no agent user to chown to), so opencode writing its
# log/state/cache there fails with EACCES — the XDG defaults under the
# agent home are the v2 behavior.
ENV LANG=C.UTF-8 \
    LC_ALL=C.UTF-8 \
    OPENCODE_DISABLE_FREE_MODELS=${OPENCODE_DISABLE_FREE_MODELS_ARG/true/0}
