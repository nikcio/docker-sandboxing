# syntax=docker/dockerfile:1

# Throwaway build stage: the runtime Node.js toolchain comes from the
# required `node` mixin, so Node is only needed to run the Playwright
# installer here.
FROM node:lts-bookworm-slim AS build

ARG PLAYWRIGHT_VERSION_ARG=latest

RUN set -e; \
    export DEBIAN_FRONTEND=noninteractive; \
    apt-get update -qq; \
    apt-get install -y -qq --no-install-recommends patchelf; \
    # Install under /opt so this mixin never collides with the `node`
    # mixin's /usr/local/lib/node_modules tree.
    install -m 0755 -d /opt/playwright /out/usr/local/bin; \
    npm install --prefix /opt/playwright "playwright@${PLAYWRIGHT_VERSION_ARG}"; \
    ln -s /opt/playwright/node_modules/.bin/playwright /out/usr/local/bin/playwright; \
    # The browser tree lives under /opt (not the agent home): a mixin's
    # layers are an overlay on an unknown base.
    PLAYWRIGHT_BROWSERS_PATH=/opt/ms-playwright /opt/playwright/node_modules/.bin/playwright install --with-deps chromium-headless-shell; \
    # The base may ship none of Chromium's shared libraries. Collect the
    # shared-library closure across all baked ELF files into a private tree
    # (skipping the glibc family and libstdc++/libgcc_s, which the base owns
    # and must not be shadowed across glibc versions).
    install -m 0755 -d /out/opt/ms-playwright-deps/lib; \
    find /opt/ms-playwright -type f | while IFS= read -r f; do \
      patchelf --print-rpath "$f" >/dev/null 2>&1 || continue; \
      ldd "$f" 2>/dev/null | awk '/=> \//{print $3}'; \
    done | sort -u | while IFS= read -r lib; do \
      case "$(basename "$lib")" in \
        ld-linux*|libc.so*|libm.so*|libgcc_s.so*|libstdc++.so*|libpthread.so*|libdl.so*|librt.so*|libresolv.so*|libnss_*.so*|libnsl.so*) continue ;; \
      esac; \
      case "$lib" in \
        /opt/ms-playwright/*) continue ;; \
      esac; \
      cp -L "$lib" "/out/opt/ms-playwright-deps/lib/$(basename "$lib")"; \
    done; \
    # Point the browser tree and its bundled libraries at the private tree;
    # RUNPATH works in non-login shells without polluting LD_LIBRARY_PATH,
    # and placing $ORIGIN first keeps Chromium's sibling libs ahead of the
    # private fallback directory.
    for f in /out/opt/ms-playwright-deps/lib/*.so*; do \
      patchelf --set-rpath '$ORIGIN' "$f"; \
    done; \
    find /opt/ms-playwright -type f | while IFS= read -r f; do \
      if patchelf --print-rpath "$f" >/dev/null 2>&1; then \
        patchelf --set-rpath '$ORIGIN:/opt/ms-playwright-deps/lib' "$f"; \
      fi; \
    done; \
    cp -a --parents /usr/share/fonts /etc/fonts /out/; \
    /out/usr/local/bin/playwright --version

FROM scratch
COPY --from=build /out/ /
COPY --from=build /opt/playwright /opt/playwright
# Owned by the agent user so runtime browser installs can write here.
COPY --from=build --chown=1000:1000 /opt/ms-playwright /opt/ms-playwright

ENV PLAYWRIGHT_BROWSERS_PATH=/opt/ms-playwright
