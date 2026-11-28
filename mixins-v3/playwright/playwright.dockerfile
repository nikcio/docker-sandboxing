# syntax=docker/dockerfile:1

# The official Node image is multi-arch: BuildKit resolves the variant
# matching every target platform (same base as the node mixin).
ARG NODE_VERSION_ARG=lts
FROM node:${NODE_VERSION_ARG}-bookworm-slim AS build

ARG PLAYWRIGHT_VERSION_ARG=latest

RUN set -e; \
    npm install -g "playwright@${PLAYWRIGHT_VERSION_ARG}"; \
    # The browser tree lives under /opt (not the agent home): a mixin's
    # layers are an overlay on an unknown base.
    PLAYWRIGHT_BROWSERS_PATH=/opt/ms-playwright npx playwright install --with-deps chromium-headless-shell; \
    install -m 0755 -d /out/usr/local; \
    cp -a /usr/local/bin /usr/local/lib /out/usr/local/; \
    # Drop the upstream image's entrypoint (could clobber a base image's
    # entrypoint) and yarn symlinks targeting /opt/yarn-* (not copied,
    # which would ship as dangling links on Node 22/24).
    rm -f /out/usr/local/bin/docker-entrypoint.sh /out/usr/local/bin/yarn /out/usr/local/bin/yarnpkg; \
    # The node linux-arm64 build links against libatomic.so.1, which the
    # slim base may lack; --parents keeps the triplet-specific directory.
    cp -a --parents /usr/lib/*/libatomic.so.1* /out/; \
    # The browser's system libraries and fonts were installed by
    # --with-deps into this throwaway build stage, and the composed base
    # may not have them (the production sandbox base ships none of the
    # chromium deps: the browser dies with "libglib-2.0.so.0: cannot
    # open shared object file" on first launch). Copy the headless
    # shell's shared-library closure into a private tree the profile
    # script puts on the loader path — minus the glibc family and
    # libstdc++/libgcc_s, which the base always has its own (newer) copy
    # of and a bookworm copy must not shadow — plus the fonts and
    # fontconfig config the build installed. Everything is staged at its
    # final path under /out, so the single COPY below lays it out as-is.
    SHELL_BIN="$(find /opt/ms-playwright -name chrome-headless-shell -type f | head -n 1)"; \
    install -m 0755 -d /out/opt/ms-playwright-deps/lib; \
    ldd "$SHELL_BIN" | awk '/=> \//{print $3}' | sort -u | while read -r lib; do \
      case "$(basename "$lib")" in \
        ld-linux*|libc.so*|libm.so*|libgcc_s.so*|libstdc++.so*) continue ;; \
      esac; \
      cp -L "$lib" "/out/opt/ms-playwright-deps/lib/$(basename "$lib")"; \
    done; \
    cp -a --parents /usr/share/fonts /etc/fonts /out/; \
    ls /out/opt/ms-playwright-deps/lib | head -n 3; \
    playwright --version

FROM scratch
COPY --from=build /out/ /
COPY --from=build /opt/ms-playwright /opt/ms-playwright

ENV PLAYWRIGHT_BROWSERS_PATH=/opt/ms-playwright

# The browser's system libraries ship with the mixin (the base may not
# have them; see the build stage) — put the private tree on the loader
# path for everything the agent launches. Appends, so a base-provided
# LD_LIBRARY_PATH keeps its entries.
COPY <<'EOF' /etc/profile.d/sbx-v3-playwright.sh
export LD_LIBRARY_PATH="${LD_LIBRARY_PATH:+$LD_LIBRARY_PATH:}/opt/ms-playwright-deps/lib"
EOF
