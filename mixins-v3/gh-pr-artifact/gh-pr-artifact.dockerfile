# syntax=docker/dockerfile:1
FROM debian:bookworm-slim AS build

ARG TARGETARCH
ARG GH_PR_ARTIFACT_VERSION_ARG=latest

RUN set -eu; \
    case "${TARGETARCH}" in \
      amd64|arm64|386|arm) ;; \
      *) echo "ERROR [gh-pr-artifact]: unsupported TARGETARCH=${TARGETARCH}" >&2; exit 1 ;; \
    esac; \
    install -m 0755 -d /var/lib/apt/sbx-install-lists; \
    export DEBIAN_FRONTEND=noninteractive; \
    { apt-get -o Dir::State::lists=/var/lib/apt/sbx-install-lists update -qq || true; }; \
    apt-get -o Dir::State::lists=/var/lib/apt/sbx-install-lists install -y -qq --no-install-recommends ca-certificates curl; \
    rm -rf /var/lib/apt/sbx-install-lists; \
    case "${GH_PR_ARTIFACT_VERSION_ARG}" in \
      ""|latest) \
        TAG="$(curl -fsSI -o /dev/null -w '%{redirect_url}' 'https://github.com/github/gh-pr-artifact/releases/latest' | sed 's|.*/||')" \
        ;; \
      v*) TAG="${GH_PR_ARTIFACT_VERSION_ARG}" ;; \
      *) TAG="v${GH_PR_ARTIFACT_VERSION_ARG}" ;; \
    esac; \
    case "${TAG}" in \
      v[0-9]*) ;; \
      *) echo "ERROR [gh-pr-artifact]: failed to resolve release tag (got '${TAG}')" >&2; exit 1 ;; \
    esac; \
    install -d -m 0755 /out/opt/gh-extensions/gh-pr-artifact; \
    curl -fsSL "https://github.com/github/gh-pr-artifact/releases/download/${TAG}/linux-${TARGETARCH}" \
      -o /out/opt/gh-extensions/gh-pr-artifact/gh-pr-artifact; \
    chmod 0755 /out/opt/gh-extensions/gh-pr-artifact/gh-pr-artifact; \
    printf 'owner: github\nname: gh-pr-artifact\nhost: github.com\ntag: %s\nispinned: false\npath: /home/agent/.local/share/gh/extensions/gh-pr-artifact/gh-pr-artifact\n' "${TAG}" \
      > /out/opt/gh-extensions/gh-pr-artifact/manifest.yml; \
    chmod 0644 /out/opt/gh-extensions/gh-pr-artifact/manifest.yml; \
    install -d -m 0755 /out/usr/share/sbx-skills/gh-pr-artifact; \
    curl -fsSL "https://github.com/github/gh-pr-artifact/archive/refs/tags/${TAG}.tar.gz" \
      | tar -xz --strip-components=3 -C /out/usr/share/sbx-skills/gh-pr-artifact \
        "gh-pr-artifact-${TAG#v}/skills/gh-pr-artifact"; \
    test -f /out/usr/share/sbx-skills/gh-pr-artifact/SKILL.md; \
    find /out/usr/share/sbx-skills/gh-pr-artifact -type d -exec chmod 0755 {} +; \
    find /out/usr/share/sbx-skills/gh-pr-artifact -type f -exec chmod 0644 {} +

FROM scratch

COPY --from=build /out/ /
