# syntax=docker/dockerfile:1
FROM debian:bookworm-slim AS build

ARG TARGETARCH
ARG GH_VERSION_ARG=latest

RUN set -e; \
    install -m 0755 -d /var/lib/apt/sbx-install-lists; \
    export DEBIAN_FRONTEND=noninteractive; \
    { apt-get -o Dir::State::lists=/var/lib/apt/sbx-install-lists update -qq || true; }; \
    apt-get -o Dir::State::lists=/var/lib/apt/sbx-install-lists install -y -qq --no-install-recommends ca-certificates curl; \
    GH_VERSION="${GH_VERSION_ARG}"; \
    case "${GH_VERSION}" in v*) GH_VERSION="${GH_VERSION#v}";; esac; \
    if [ "${GH_VERSION}" = "latest" ] || [ -z "${GH_VERSION}" ]; then \
      GH_TAG="$(curl -fsSLI -o /dev/null -w '%{url_effective}' https://github.com/cli/cli/releases/latest | sed 's|.*/||')"; \
      GH_VERSION="${GH_TAG#v}"; \
    else \
      GH_TAG="v${GH_VERSION}"; \
    fi; \
    case "${GH_TAG}" in \
      v[0-9]*) ;; \
      *) echo "could not resolve the gh release (got '${GH_TAG}')" >&2; exit 1 ;; \
    esac; \
    case "${TARGETARCH}" in \
      amd64) GH_ARCH=amd64 ;; \
      arm64) GH_ARCH=arm64 ;; \
      arm) GH_ARCH=armv6 ;; \
      386) GH_ARCH=386 ;; \
      *) echo "unsupported platform: linux/${TARGETARCH}" >&2; exit 1 ;; \
    esac; \
    curl -fsSL "https://github.com/cli/cli/releases/download/${GH_TAG}/gh_${GH_VERSION}_linux_${GH_ARCH}.tar.gz" -o /tmp/gh.tar.gz; \
    tar -xzf /tmp/gh.tar.gz -C /tmp; \
    install -m 0755 "/tmp/gh_${GH_VERSION}_linux_${GH_ARCH}/bin/gh" /usr/local/bin/gh; \
    /usr/local/bin/gh --version

FROM scratch

COPY --from=build /usr/local/bin/gh /usr/local/bin/gh
