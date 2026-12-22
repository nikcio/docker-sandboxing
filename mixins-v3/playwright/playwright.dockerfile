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
    # Install under /opt so the mixin never overwrites the node mixin's
    # /usr/local/lib/node_modules tree.
    install -m 0755 -d /opt/playwright /out/usr/local/bin; \
    npm install --prefix /opt/playwright "playwright@${PLAYWRIGHT_VERSION_ARG}"; \
    ln -s /opt/playwright/node_modules/.bin/playwright /out/usr/local/bin/playwright; \
    # The browser tree lives under /opt (not the agent home): a mixin's
    # layers are an overlay on an unknown base.
    PLAYWRIGHT_BROWSERS_PATH=/opt/ms-playwright /opt/playwright/node_modules/.bin/playwright install --with-deps chromium-headless-shell; \
    # The base may ship none of Chromium's shared libraries. Copy their
    # closure into a private tree (minus the glibc/libstdc++ family, which
    # the base owns) instead of writing to system paths the base may use.
    SHELL_BIN="$(find /opt/ms-playwright -name chrome-headless-shell -type f | head -n 1)"; \
    install -m 0755 -d /out/opt/ms-playwright-deps/lib; \
    ldd "$SHELL_BIN" | awk '/=> \//{print $3}' | sort -u | while read -r lib; do \
      case "$(basename "$lib")" in \
        ld-linux*|libc.so*|libm.so*|libgcc_s.so*|libstdc++.so*|libpthread.so*|libdl.so*|librt.so*) continue ;; \
      esac; \
      cp -L "$lib" "/out/opt/ms-playwright-deps/lib/$(basename "$lib")"; \
    done; \
    # Point the browser and its bundled libraries at the private tree;
    # RUNPATH works in non-login shells where profile scripts never run.
    for f in /out/opt/ms-playwright-deps/lib/*.so*; do \
      patchelf --set-rpath '$ORIGIN' "$f"; \
    done; \
    find /opt/ms-playwright -type f | while IFS= read -r f; do \
      if patchelf --print-rpath "$f" >/dev/null 2>&1; then \
        patchelf --set-rpath '/opt/ms-playwright-deps/lib:$ORIGIN' "$f"; \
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
