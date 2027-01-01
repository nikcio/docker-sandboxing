# syntax=docker/dockerfile:1
FROM debian:bookworm-slim AS build

ARG TARGETARCH
ARG GH_SKYLINE_VERSION_ARG=latest

RUN set -eu; \
    case "${TARGETARCH}" in \
      amd64|arm64|386|arm) ;; \
      *) echo "ERROR [gh-skyline]: unsupported TARGETARCH=${TARGETARCH}" >&2; exit 1 ;; \
    esac; \
    install -m 0755 -d /var/lib/apt/sbx-install-lists; \
    export DEBIAN_FRONTEND=noninteractive; \
    { apt-get -o Dir::State::lists=/var/lib/apt/sbx-install-lists update -qq || true; }; \
    apt-get -o Dir::State::lists=/var/lib/apt/sbx-install-lists install -y -qq --no-install-recommends ca-certificates curl; \
    rm -rf /var/lib/apt/sbx-install-lists; \
    case "${GH_SKYLINE_VERSION_ARG}" in \
      ""|latest) \
        TAG="$(curl -fsSI -o /dev/null -w '%{redirect_url}' 'https://github.com/github/gh-skyline/releases/latest' | sed 's|.*/||')" \
        ;; \
      v*) TAG="${GH_SKYLINE_VERSION_ARG}" ;; \
      *) TAG="v${GH_SKYLINE_VERSION_ARG}" ;; \
    esac; \
    case "${TAG}" in \
      v[0-9]*) ;; \
      *) echo "ERROR [gh-skyline]: failed to resolve release tag (got '${TAG}')" >&2; exit 1 ;; \
    esac; \
    install -d -m 0755 /out/opt/gh-extensions/gh-skyline; \
    curl -fsSL "https://github.com/github/gh-skyline/releases/download/${TAG}/linux-${TARGETARCH}" \
      -o /out/opt/gh-extensions/gh-skyline/gh-skyline; \
    chmod 0755 /out/opt/gh-extensions/gh-skyline/gh-skyline; \
    printf 'owner: github\nname: gh-skyline\nhost: github.com\ntag: %s\nispinned: false\npath: /home/agent/.local/share/gh/extensions/gh-skyline/gh-skyline\n' "${TAG}" \
      > /out/opt/gh-extensions/gh-skyline/manifest.yml; \
    chmod 0644 /out/opt/gh-extensions/gh-skyline/manifest.yml

FROM scratch

COPY --from=build /out/ /
