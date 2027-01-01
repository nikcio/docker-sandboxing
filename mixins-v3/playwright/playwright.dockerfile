# syntax=docker/dockerfile:1

# The official Node image is multi-arch: BuildKit resolves the variant
# matching every target platform (same base as the node mixin).
ARG NODE_VERSION_ARG=lts
FROM node:${NODE_VERSION_ARG}-bookworm-slim AS build

ARG PLAYWRIGHT_VERSION_ARG=latest
ARG PLAYWRIGHT_FULL_BROWSER_ARG=false

# Create /out parent directories explicitly before COPY so every intermediate
# directory ships as 0755 in the FROM scratch layer.
RUN install -m 0755 -d \
      /out/opt/ms-playwright-helpers \
      /out/opt/ms-playwright-deps/lib \
      /out/etc/gtk-3.0 \
      /out/etc/gtk-4.0 \
      /out/usr/local/bin \
      /out/usr/local/share/dbus-1/services

# Short-circuit IPv6 DNS `all: true` lookups that stall or fail on IPv4-only
# networks during Playwright downloads (also shipped for runtime opt-in).
COPY --chmod=0644 <<'EOF' /out/opt/ms-playwright-helpers/pw-ipv4.cjs
const dns = require('node:dns').promises;
const lookup = dns.lookup;
dns.lookup = (host, opts) => (opts?.family === 6 && opts.all ? Promise.resolve([]) : lookup(host, opts));
EOF

RUN set -eu; \
    case "${PLAYWRIGHT_FULL_BROWSER_ARG}" in \
      true) PLAYWRIGHT_TARGETS="chromium chromium-headless-shell" ;; \
      false) PLAYWRIGHT_TARGETS="chromium-headless-shell" ;; \
      *) echo "Invalid PLAYWRIGHT_FULL_BROWSER_ARG: ${PLAYWRIGHT_FULL_BROWSER_ARG} (expected true or false)" >&2; exit 1 ;; \
    esac; \
    export DEBIAN_FRONTEND=noninteractive; \
    apt-get update -qq; \
    apt-get install -y -qq --no-install-recommends \
      patchelf \
      fontconfig \
      fonts-noto-color-emoji \
      fonts-noto-core \
      fonts-liberation2; \
    npm install -g "playwright@${PLAYWRIGHT_VERSION_ARG}"; \
    # The browser tree lives under /opt (not the agent home): a mixin's
    # layers are an overlay on an unknown base.
    NODE_OPTIONS="${NODE_OPTIONS:+$NODE_OPTIONS }--require /out/opt/ms-playwright-helpers/pw-ipv4.cjs" \
      PLAYWRIGHT_BROWSERS_PATH=/opt/ms-playwright \
      npx playwright install --with-deps ${PLAYWRIGHT_TARGETS}; \
    # Rebuild fontconfig caches after --with-deps so any font added by either
    # apt step is indexed before /var/cache/fontconfig is copied out.
    fc-cache -f; \
    rm -rf /var/lib/apt/lists/*

RUN set -eu; \
    cp -a /usr/local/bin /usr/local/lib /out/usr/local/; \
    # Drop the upstream image's entrypoint (could clobber a base image's
    # entrypoint) and yarn symlinks targeting /opt/yarn-* (not copied,
    # which would ship as dangling links on Node 22/24).
    rm -f /out/usr/local/bin/docker-entrypoint.sh /out/usr/local/bin/yarn /out/usr/local/bin/yarnpkg; \
    # The node linux-arm64 build links against libatomic.so.1, which the
    # slim base may lack; --parents keeps the triplet-specific directory.
    cp -a --parents /usr/lib/*/libatomic.so.1* /out/; \
    # Copy the shared-library closure of every dynamic ELF under
    # /opt/ms-playwright into a private directory and rewrite RUNPATH instead
    # of exporting LD_LIBRARY_PATH, so Chromium runs in both login and
    # non-login shells without shadowing base-image libraries for unrelated
    # processes. Skip the glibc family and libstdc++/libgcc_s so the base
    # image's own versions are always used.
    elf_list="$(mktemp)"; \
    dyn_elf_list="$(mktemp)"; \
    lib_list="$(mktemp)"; \
    node -e ' \
      const fs = require("node:fs"); \
      const path = require("node:path"); \
      function walk(dir) { \
        for (const ent of fs.readdirSync(dir, { withFileTypes: true })) { \
          const p = path.join(dir, ent.name); \
          if (ent.isDirectory()) walk(p); \
          else if (ent.isFile()) { \
            const fd = fs.openSync(p, "r"); \
            const buf = Buffer.alloc(4); \
            const n = fs.readSync(fd, buf, 0, 4, 0); \
            fs.closeSync(fd); \
            if (n === 4 && buf[0] === 0x7f && buf[1] === 0x45 && buf[2] === 0x4c && buf[3] === 0x46) { \
              process.stdout.write(p + "\n"); \
            } \
          } \
        } \
      } \
      walk("/opt/ms-playwright"); \
    ' | sort -u > "$elf_list"; \
    : > "$dyn_elf_list"; \
    : > "$lib_list"; \
    while IFS= read -r elf; do \
      if ! rpath="$(patchelf --print-rpath "$elf" 2>/dev/null)"; then \
        echo "skipping non-dynamic ELF $elf" >&2; \
        continue; \
      fi; \
      if [ -n "$rpath" ]; then \
        echo "existing rpath $elf: $rpath" >&2; \
      fi; \
      printf '%s\n' "$elf" >> "$dyn_elf_list"; \
      (ldd "$elf" 2>/dev/null || true) | awk '/=> \//{print $3}' >> "$lib_list"; \
    done < "$elf_list"; \
    # libnss3 dlopens libsoftokn3.so and sibling NSS modules when
    # initializing TLS/HTTPS, so ldd on Chromium never discovers them.
    # Query libnss3 directly so the layout works across Debian releases/arches.
    dpkg-query -L libnss3 | while IFS= read -r nss_lib; do \
      case "$nss_lib" in \
        *.so|*.so.*) [ -f "$nss_lib" ] || continue ;; \
        *) continue ;; \
      esac; \
      echo "including NSS module $nss_lib" >&2; \
      printf '%s\n' "$nss_lib" >> "$lib_list"; \
      (ldd "$nss_lib" 2>/dev/null || true) | awk '/=> \//{print $3}' >> "$lib_list"; \
    done; \
    sort -u "$lib_list" | while IFS= read -r lib; do \
      case "$lib" in \
        /opt/ms-playwright/*) continue ;; \
      esac; \
      case "$(basename "$lib")" in \
        ld-linux*|libc.so*|libm.so*|libgcc_s.so*|libstdc++.so*|libpthread.so*|libdl.so*|librt.so*|libresolv.so*|libnss_*.so*|libnsl.so*) continue ;; \
      esac; \
      cp -L "$lib" "/out/opt/ms-playwright-deps/lib/$(basename "$lib")"; \
    done; \
    for so in /out/opt/ms-playwright-deps/lib/*.so*; do \
      [ -f "$so" ] || continue; \
      if patchelf --print-rpath "$so" >/dev/null 2>&1; then \
        patchelf --set-rpath '$ORIGIN' "$so"; \
      fi; \
    done; \
    while IFS= read -r elf; do \
      patchelf --set-rpath '$ORIGIN:/opt/ms-playwright-deps/lib' "$elf"; \
    done < "$dyn_elf_list"; \
    echo "patched $(wc -l < "$dyn_elf_list") dynamic ELFs, copied $(ls /out/opt/ms-playwright-deps/lib | wc -l) libs" >&2; \
    rm -f "$elf_list" "$dyn_elf_list" "$lib_list"; \
    # Ship fontconfig config, rules, and prebuilt cache alongside the fonts
    # because minimal sandbox bases do not include /usr/share/fonts,
    # /usr/share/fontconfig, or fc-cache. Repoint /etc/alternatives font
    # symlinks directly to their targets so every link resolves inside the
    # overlay.
    cp -a --parents /usr/share/fonts /usr/share/fontconfig /etc/fonts /var/cache/fontconfig /out/; \
    find /out/usr/share/fonts -type l | while IFS= read -r link; do \
      case "$(readlink "$link")" in \
        /etc/alternatives/*) \
          target="$(readlink -f "$link")"; \
          if [ -e "$target" ]; then \
            rm -f "$link"; \
            case "$target" in \
              /usr/share/fonts/*) ln -s "$target" "$link" ;; \
              *) cp -L "$target" "$link" ;; \
            esac; \
          fi ;; \
      esac; \
    done; \
    ls /out/opt/ms-playwright-deps/lib | head -n 3; \
    playwright --version

COPY --chmod=0644 <<'EOF' /out/etc/gtk-3.0/settings.ini
[Settings]
gtk-application-prefer-dark-theme=1
EOF

COPY --chmod=0644 <<'EOF' /out/etc/gtk-4.0/settings.ini
[Settings]
gtk-application-prefer-dark-theme=1
EOF

# Fast-fail desktop portal activation in headless sessions without requiring systemd.
COPY --chmod=0644 <<'EOF' /out/usr/local/share/dbus-1/services/org.freedesktop.portal.Desktop.service
[D-BUS Service]
Name=org.freedesktop.portal.Desktop
Exec=/bin/sh -c '[ -n "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ] && exec /usr/libexec/xdg-desktop-portal || exit 1'
EOF

COPY --chmod=0755 <<'EOF' /out/usr/local/bin/google-chrome
#!/bin/sh
set -eu

browsers_dir="${PLAYWRIGHT_BROWSERS_PATH:-/opt/ms-playwright}"
chrome_bin=""

old_ifs="$IFS"
IFS='
'
for candidate in $(printf '%s\n' "$browsers_dir"/chromium-*/chrome-linux*/chrome | sort -V); do
  if [ -x "$candidate" ]; then
    chrome_bin="$candidate"
  fi
done
IFS="$old_ifs"

if [ -z "$chrome_bin" ]; then
  for candidate in /usr/bin/google-chrome-stable /usr/bin/chromium /usr/bin/chromium-browser; do
    if [ -x "$candidate" ]; then
      chrome_bin="$candidate"
      break
    fi
  done
fi

if [ -z "$chrome_bin" ]; then
  echo "google-chrome: no full Chromium binary found under ${browsers_dir} or in /usr/bin. Rebuild the playwright mixin with fullBrowser=\"true\" or install Chromium." >&2
  exit 1
fi

has_no_first_run=0
has_no_default_browser_check=0
has_password_store=0
has_window_mode=0

for arg in "$@"; do
  case "$arg" in
    --) break ;;
    --no-first-run) has_no_first_run=1 ;;
    --no-default-browser-check) has_no_default_browser_check=1 ;;
    --password-store=*) has_password_store=1 ;;
    --headless|--headless=*|--window-*|--start-*|--kiosk) has_window_mode=1 ;;
  esac
done

if [ -n "${DISPLAY:-}" ] && [ "$has_window_mode" -eq 0 ]; then
  set -- --start-maximized "$@"
fi
if [ "$has_password_store" -eq 0 ]; then
  set -- --password-store=basic "$@"
fi
if [ "$has_no_default_browser_check" -eq 0 ]; then
  set -- --no-default-browser-check "$@"
fi
if [ "$has_no_first_run" -eq 0 ]; then
  set -- --no-first-run "$@"
fi

exec "$chrome_bin" "$@"
EOF

FROM scratch
COPY --from=build /out/ /
# Owned by the agent user (uid 1000) so extra browser revisions can be
# installed at runtime with `npx playwright install`.
COPY --from=build --chown=1000:1000 /opt/ms-playwright /opt/ms-playwright

ENV PLAYWRIGHT_BROWSERS_PATH=/opt/ms-playwright
