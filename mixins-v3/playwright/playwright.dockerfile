# syntax=docker/dockerfile:1

# Throwaway build stage using the official multi-arch Node image solely to
# install Playwright and Chromium; the runtime Node.js toolchain comes from
# the required `node` mixin.
FROM node:lts-bookworm-slim AS build

ARG PLAYWRIGHT_VERSION_ARG=latest

RUN set -e; \
    export DEBIAN_FRONTEND=noninteractive; \
    apt-get update -qq; \
    apt-get install -y -qq --no-install-recommends patchelf; \
    # Install Playwright under /opt so this mixin never collides with the
    # `node` mixin's /usr/local/lib/node_modules tree.
    install -m 0755 -d /opt/playwright /out/usr/local/bin; \
    npm install --prefix /opt/playwright "playwright@${PLAYWRIGHT_VERSION_ARG}"; \
    ln -s /opt/playwright/node_modules/.bin/playwright /out/usr/local/bin/playwright; \
    # The browser tree lives under /opt (not the agent home): a mixin's
    # layers are an overlay on an unknown base.
    PLAYWRIGHT_BROWSERS_PATH=/opt/ms-playwright /opt/playwright/node_modules/.bin/playwright install --with-deps chromium-headless-shell; \
    # Copy the headless shell's shared-library closure into a private tree
    # (minus the glibc/libstdc++ family, which the base owns) and set
    # RUNPATH directly on the browser binary and bundled libraries so it
    # works in both login and non-login shells without polluting
    # LD_LIBRARY_PATH for unrelated tools.
    SHELL_BIN="$(find /opt/ms-playwright -name chrome-headless-shell -type f | head -n 1)"; \
    install -m 0755 -d /out/opt/ms-playwright-deps/lib; \
    ldd "$SHELL_BIN" | awk '/=> \//{print $3}' | sort -u | while read -r lib; do \
      case "$(basename "$lib")" in \
        ld-linux*|libc.so*|libm.so*|libgcc_s.so*|libstdc++.so*|libpthread.so*|libdl.so*|librt.so*) continue ;; \
      esac; \
      cp -L "$lib" "/out/opt/ms-playwright-deps/lib/$(basename "$lib")"; \
    done; \
    for f in /out/opt/ms-playwright-deps/lib/*.so*; do \
      patchelf --set-rpath '$ORIGIN' "$f"; \
    done; \
    # Patch every ELF file in the baked browser tree (the shell, helper
    # executables, and bundled shared libraries), not just the main binary.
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
