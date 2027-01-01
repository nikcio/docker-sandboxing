# syntax=docker/dockerfile:1
FROM debian:trixie-slim AS build

ARG TARGETARCH
ARG FD_VERSION_ARG=latest
ARG DELTA_VERSION_ARG=latest
ARG JUST_VERSION_ARG=latest
ARG HYPERFINE_VERSION_ARG=latest
ARG GIT_LFS_VERSION_ARG=latest
ARG TOKEI_VERSION_ARG=
ARG SQLITE3_VERSION_ARG=
ARG RSYNC_VERSION_ARG=
ARG FILE_VERSION_ARG=
ARG BC_VERSION_ARG=

RUN set -e; \
    case "${TARGETARCH}" in \
      amd64) RUST_ARCH=x86_64; DELTA_TARGET=x86_64-unknown-linux-musl; LFS_ARCH=amd64 ;; \
      arm64) RUST_ARCH=aarch64; DELTA_TARGET=aarch64-unknown-linux-gnu; LFS_ARCH=arm64 ;; \
      *) echo "unsupported platform: linux/${TARGETARCH}" >&2; exit 1 ;; \
    esac; \
    install -m 0755 -d /var/lib/apt/sbx-install-lists /out/usr/local/bin /out/opt/agent-tools/lib /out/usr/share/misc; \
    export DEBIAN_FRONTEND=noninteractive; \
    { apt-get -o Dir::State::lists=/var/lib/apt/sbx-install-lists update -qq || true; }; \
    apt_spec() { if [ -n "$2" ]; then printf '%s=%s' "$1" "$2"; else printf '%s' "$1"; fi; }; \
    apt-get -o Dir::State::lists=/var/lib/apt/sbx-install-lists install -y -qq --no-install-recommends \
      ca-certificates curl patchelf tar gzip \
      "$(apt_spec tokei "${TOKEI_VERSION_ARG}")" \
      "$(apt_spec sqlite3 "${SQLITE3_VERSION_ARG}")" \
      "$(apt_spec rsync "${RSYNC_VERSION_ARG}")" \
      "$(apt_spec file "${FILE_VERSION_ARG}")" \
      "$(apt_spec bc "${BC_VERSION_ARG}")"; \
    rm -rf /var/lib/apt/sbx-install-lists; \
    latest_tag() { \
      url="$(curl -fsSI -o /dev/null -w '%{redirect_url}' "https://github.com/${1}/releases/latest")"; \
      tag="${url##*/}"; \
      case "${tag}" in \
        ""|latest) echo "failed to resolve latest tag for ${1}: ${url}" >&2; exit 1 ;; \
      esac; \
      printf '%s' "${tag}"; \
    }; \
    resolve_v_tag() { \
      case "$2" in \
        ""|latest) latest_tag "$1" ;; \
        v*) printf '%s' "$2" ;; \
        *) printf 'v%s' "$2" ;; \
      esac; \
    }; \
    resolve_plain_ver() { \
      case "$2" in \
        ""|latest) tag="$(latest_tag "$1")"; printf '%s' "${tag#v}" ;; \
        v*) printf '%s' "${2#v}" ;; \
        *) printf '%s' "$2" ;; \
      esac; \
    }; \
    tmp="$(mktemp -d)"; \
    trap 'rm -rf "$tmp"' EXIT; \
    FD_TAG="$(resolve_v_tag sharkdp/fd "${FD_VERSION_ARG}")"; \
    curl -fsSL "https://github.com/sharkdp/fd/releases/download/${FD_TAG}/fd-${FD_TAG}-${RUST_ARCH}-unknown-linux-musl.tar.gz" | tar -xzf - -C "$tmp"; \
    install -m 0755 "${tmp}/fd-${FD_TAG}-${RUST_ARCH}-unknown-linux-musl/fd" /out/usr/local/bin/fd; \
    # dandavison/delta ships no aarch64 musl archive, so arm64 uses the gnu build.
    DELTA_VER="$(resolve_plain_ver dandavison/delta "${DELTA_VERSION_ARG}")"; \
    curl -fsSL "https://github.com/dandavison/delta/releases/download/${DELTA_VER}/delta-${DELTA_VER}-${DELTA_TARGET}.tar.gz" | tar -xzf - -C "$tmp"; \
    install -m 0755 "${tmp}/delta-${DELTA_VER}-${DELTA_TARGET}/delta" /out/usr/local/bin/delta; \
    JUST_VER="$(resolve_plain_ver casey/just "${JUST_VERSION_ARG}")"; \
    mkdir -p "${tmp}/just"; \
    curl -fsSL "https://github.com/casey/just/releases/download/${JUST_VER}/just-${JUST_VER}-${RUST_ARCH}-unknown-linux-musl.tar.gz" | tar -xzf - -C "${tmp}/just"; \
    install -m 0755 "${tmp}/just/just" /out/usr/local/bin/just; \
    HYPERFINE_TAG="$(resolve_v_tag sharkdp/hyperfine "${HYPERFINE_VERSION_ARG}")"; \
    curl -fsSL "https://github.com/sharkdp/hyperfine/releases/download/${HYPERFINE_TAG}/hyperfine-${HYPERFINE_TAG}-${RUST_ARCH}-unknown-linux-musl.tar.gz" | tar -xzf - -C "$tmp"; \
    install -m 0755 "${tmp}/hyperfine-${HYPERFINE_TAG}-${RUST_ARCH}-unknown-linux-musl/hyperfine" /out/usr/local/bin/hyperfine; \
    LFS_TAG="$(resolve_v_tag git-lfs/git-lfs "${GIT_LFS_VERSION_ARG}")"; \
    LFS_VER="${LFS_TAG#v}"; \
    curl -fsSL "https://github.com/git-lfs/git-lfs/releases/download/${LFS_TAG}/git-lfs-linux-${LFS_ARCH}-${LFS_TAG}.tar.gz" | tar -xzf - -C "$tmp"; \
    install -m 0755 "${tmp}/git-lfs-${LFS_VER}/git-lfs" /out/usr/local/bin/git-lfs; \
    # Stage apt-installed tools with their non-glibc shared-library closure and
    # rewrite RUNPATH so they run on bases lacking those distro libraries.
    for bin in tokei sqlite3 rsync file bc; do \
      cp -L "$(command -v "$bin")" "/out/usr/local/bin/${bin}"; \
      chmod 0755 "/out/usr/local/bin/${bin}"; \
    done; \
    # Copy /usr/lib/file so magic.mgc symlinks under /usr/share/{misc,file} resolve.
    cp -a --parents /usr/lib/file /usr/share/file /usr/share/misc/magic.mgc /out/; \
    ldd /out/usr/local/bin/* 2>/dev/null | awk '/=> \//{print $3}' | sort -u | while read -r lib; do \
      base="$(basename "$lib")"; \
      case "$base" in \
        ld-linux*|libc.so*|libm.so*|libgcc_s.so*|libstdc++.so*|libpthread.so*|libdl.so*|librt.so*|libresolv.so*|libnss_*.so*|libnsl.so*) continue ;; \
      esac; \
      [ -e "/out/opt/agent-tools/lib/${base}" ] || cp -L "$lib" "/out/opt/agent-tools/lib/${base}"; \
    done; \
    for lib in /out/opt/agent-tools/lib/*.so*; do \
      [ -f "$lib" ] && patchelf --set-rpath '$ORIGIN' "$lib"; \
    done; \
    for bin in tokei sqlite3 rsync file bc; do \
      if ldd "/out/usr/local/bin/${bin}" 2>/dev/null | grep -q '=> /'; then \
        patchelf --set-rpath '/opt/agent-tools/lib' "/out/usr/local/bin/${bin}"; \
      fi; \
    done; \
    /out/usr/local/bin/fd --version; \
    /out/usr/local/bin/delta --version; \
    /out/usr/local/bin/just --version; \
    /out/usr/local/bin/hyperfine --version; \
    /out/usr/local/bin/git-lfs --version; \
    /out/usr/local/bin/tokei --version; \
    /out/usr/local/bin/sqlite3 --version; \
    /out/usr/local/bin/rsync --version | head -n 1; \
    /out/usr/local/bin/file --version | head -n 1; \
    /out/usr/local/bin/bc --version | head -n 1

FROM scratch
COPY --from=build /out/ /
