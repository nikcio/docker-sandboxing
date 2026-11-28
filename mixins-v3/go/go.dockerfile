# syntax=docker/dockerfile:1

# The official Go image is multi-arch: BuildKit resolves the variant
# matching every target platform. `1` tracks the newest stable Go 1.x on
# the bookworm channel; a version pin (`1.25`, `1.25.4`) selects that tag.
ARG GO_VERSION_ARG=1
FROM golang:${GO_VERSION_ARG}-bookworm AS build

RUN set -e; \
    install -m 0755 -d /out/usr/local/bin; \
    cp -a /usr/local/go /out/usr/local/go; \
    # The PATH links stay symlinks: the go binary finds GOROOT through its
    # executable path, so a dereferenced copy under /usr/local/bin runs but
    # cannot locate its toolchain ("go: cannot find GOROOT directory") —
    # it must stay a symlink to /usr/local/go/bin/go.
    ln -s /usr/local/go/bin/go /out/usr/local/bin/go; \
    ln -s /usr/local/go/bin/gofmt /out/usr/local/bin/gofmt; \
    go version

FROM scratch
COPY --from=build /out/ /

# `go install` results on PATH. GOBIN is left at Go's default, $HOME/go/bin
# (the v2 mixin added the same entry); nothing is claimed in the agent home,
# Go writes there at the user's request.
COPY <<'EOF' /etc/profile.d/sbx-v3-go.sh
export PATH=$PATH:"${HOME}/go/bin"
EOF
