# syntax=docker/dockerfile:1

# The official Bun image is multi-arch: BuildKit resolves the variant
# matching every target platform. `latest` tracks the newest release; a
# version tag (`1`, `1.5`, `1.5.0`) selects that release.
ARG BUN_VERSION_ARG=latest
FROM oven/bun:${BUN_VERSION_ARG} AS build

RUN set -e; \
    install -m 0755 -d /out/usr/local/bin /out/etc/profile.d; \
    # Copy from the glibc-based official image: upstream's *-musl release
    # archives dynamically link /lib/ld-musl-*.so.1 and fail on glibc bases.
    cp -a /usr/local/bin/bun /out/usr/local/bin/bun; \
    ln -s /usr/local/bin/bun /out/usr/local/bin/bunx; \
    printf '%s\n' \
      'case ":$PATH:" in' \
      '  *:"${HOME}/.bun/bin":*) ;;' \
      '  *) export PATH="$PATH:${HOME}/.bun/bin" ;;' \
      'esac' > /out/etc/profile.d/sbx-v3-bun.sh; \
    chmod 0644 /out/etc/profile.d/sbx-v3-bun.sh; \
    /out/usr/local/bin/bun --version

FROM scratch
COPY --from=build /out/ /

# `bun install -g` defaults to $HOME/.bun/bin (agent-writable); add it to
# PATH without creating /home/agent in the mixin layer (matches go/dotnet).
ENV PATH=/home/agent/.bun/bin
