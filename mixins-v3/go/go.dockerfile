# syntax=docker/dockerfile:1

# The official Go image is multi-arch: BuildKit resolves the variant
# matching every target platform. `1` tracks the newest stable Go 1.x on
# the bookworm channel; a version pin (`1.25`, `1.25.4`) selects that tag.
ARG GO_VERSION_ARG=1
FROM golang:${GO_VERSION_ARG}-bookworm AS build

RUN set -e; \
    install -m 0755 -d /out/opt /out/usr/local/bin; \
    # The toolchain root ships under /opt (not /usr/local/go, the image
    # layout): a mixin's layers are an overlay on an unknown base, and a
    # base image may already own the canonical path.
    cp -a /usr/local/go /out/opt/go; \
    # The PATH links stay symlinks: the go binary finds GOROOT through its
    # executable path, so a dereferenced copy under /usr/local/bin runs but
    # cannot locate its toolchain ("go: cannot find GOROOT directory") —
    # it must stay a symlink to /opt/go/bin/go.
    ln -s /opt/go/bin/go /out/usr/local/bin/go; \
    ln -s /opt/go/bin/gofmt /out/usr/local/bin/gofmt; \
    env -u GOROOT /out/opt/go/bin/go version

FROM scratch
COPY --from=build /out/ /

# `go install` results on PATH for both non-login shells (ENV PATH merges
# into the composed image) and login shells with a custom $HOME.
ENV PATH=/home/agent/go/bin

COPY <<'EOF' /etc/profile.d/sbx-v3-go.sh
case ":$PATH:" in
  *:"${HOME}/go/bin":*) ;;
  *) export PATH="$PATH:${HOME}/go/bin" ;;
esac
EOF
