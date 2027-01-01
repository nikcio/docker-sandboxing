# playwright (v3)

Playwright + the Chromium headless shell (optionally full Chromium), bundled
fonts, and browser helpers on the official Node image, baked into the mixin
layer at image build.

## Build / use

Add the mixin to the `kits:` list in your project's `sbxenv.yaml` (pin
`&ref=<tag>` to a release, as the [examples](../../examples) do):

```yaml
kits:
  - git+https://github.com/nikcio/docker-sandboxing.git#dir=mixins-v3/playwright   # Playwright + Chromium headless shell
```

To also bake full Chromium for headed or virtual desktop use:

```yaml
kits:
  - source: git+https://github.com/nikcio/docker-sandboxing.git#dir=mixins-v3/playwright
    args:
      fullBrowser: "true"
```

For local development, point `--kit` at the directory instead —
`sbx run <agent> . --kit ./mixins-v3/playwright` — or build the image
yourself:

```bash
docker buildx build -f mixins-v3/playwright/playwright.yaml -t my/playwright-mixin:dev mixins-v3/playwright/
```

## Build args

| Arg | Default | Description |
| --- | ------- | ----------- |
| `playwrightVersion` | `latest` | Playwright version |
| `nodeVersion` | `lts` | Node.js version — an official Node image tag (`lts`, `current`, a major like `22`, or a full version) |
| `fullBrowser` | `false` | Bake full Chromium alongside `chromium-headless-shell` (`true` or `false`) |

## How it works

- Node comes from the official multi-arch `node:<version>-bookworm-slim`
  image (same base as the `node` mixin): BuildKit resolves the
  amd64/arm64/... variant per platform, and the whole `/usr/local` tree
  (node, npm, npx, corepack) plus `libatomic.so.1` ships in the layer.
  No nvm, no create-time install. When composing `playwright` alongside
  the `node` mixin, set the same `nodeVersion` on both so the later
  layer does not overwrite the pinned Node version under `/usr/local`.
- Playwright is installed globally via npm (pinned with
  `playwrightVersion` if set), then `npx playwright install --with-deps`
  bakes `chromium-headless-shell` — or both `chromium` and
  `chromium-headless-shell` when `fullBrowser` is `"true"` — into
  `/opt/ms-playwright`. `PLAYWRIGHT_BROWSERS_PATH=/opt/ms-playwright`
  ships as image environment, and `/opt/ms-playwright` is owned by uid
  `1000` so additional browser revisions can be installed at runtime with
  `npx playwright install` using the egress below.
- The shared-library closure across all ELF files under
  `/opt/ms-playwright` (minus the glibc family and `libstdc++`/`libgcc_s`,
  which the base image owns, and libraries already bundled under
  `/opt/ms-playwright`) plus the runtime-loaded `libnss3` modules
  (`libsoftokn3`, `libfreebl*`, `libnssckbi`, `libnssdbm3`, etc.,
  required for HTTPS) and their dependencies is copied into
  `/opt/ms-playwright-deps/lib`. `patchelf` sets `RUNPATH` to `$ORIGIN`
  on those copied libraries and `$ORIGIN:/opt/ms-playwright-deps/lib` on
  every dynamic ELF under `/opt/ms-playwright`, so Chromium runs in both login and non-login
  shells without setting `LD_LIBRARY_PATH`.
- `fonts-noto-color-emoji`, `fonts-noto-core`, and `fonts-liberation2`
  are installed in the build stage, indexed with `fc-cache -f`, and
  shipped with `/etc/fonts`, `/usr/share/fontconfig`, `/usr/share/fonts`
  (with `/etc/alternatives` symlinks repointed directly to their
  targets), and `/var/cache/fontconfig` so minimal sandbox bases render
  Unicode and emoji glyphs out of the box.
- `/opt/ms-playwright-helpers/pw-ipv4.cjs` short-circuits
  `dns.promises.lookup(host, { family: 6, all: true })` to `[]` to avoid
  stalls on IPv4-only networks. It is preloaded via `NODE_OPTIONS` during
  `npx playwright install` at build time and remains available for opt-in
  runtime use with
  `NODE_OPTIONS="--require /opt/ms-playwright-helpers/pw-ipv4.cjs"`.
- `/usr/local/bin/google-chrome` resolves full Chromium under
  `${PLAYWRIGHT_BROWSERS_PATH:-/opt/ms-playwright}/chromium-*/chrome-linux*/chrome`
  (falling back to `/usr/bin/google-chrome-stable`, `/usr/bin/chromium`,
  or `/usr/bin/chromium-browser`), exiting with a hint to rebuild with
  `fullBrowser="true"` if none is installed. It prepends `--no-first-run`,
  `--no-default-browser-check`, and `--password-store=basic` (unless
  already passed), and adds `--start-maximized` when `DISPLAY` is set and
  no `--headless*`, `--window-*`, `--start-*`, or `--kiosk` flag is
  present.
- `/etc/gtk-3.0/settings.ini` and `/etc/gtk-4.0/settings.ini` enable
  `gtk-application-prefer-dark-theme=1`.
- `/usr/local/share/dbus-1/services/org.freedesktop.portal.Desktop.service`
  exits immediately when neither `DISPLAY` nor `WAYLAND_DISPLAY` is set,
  avoiding D-Bus activation stalls in headless sessions without systemd.
- The sandbox has no display server by default, so browsers run headless
  unless a display server (such as Xvfb or a virtual desktop) is supplied.
- The versions resolve the pinned tags at build, so the image is a
  snapshot: rebuild (or pin via the build args) to update it.

## Agent context

Declares optional `com.docker.sandbox/agent-context@1` and `@2` entries
covering `PLAYWRIGHT_BROWSERS_PATH`, `fullBrowser`, the `google-chrome`
wrapper, the `pw-ipv4.cjs` helper, inspecting page state after a browser
timeout before retrying a click, and `network-policy` egress for external
test targets.

## Runtime egress

`registry.npmjs.org` + wildcard (npm package installs/updates),
`cdn.playwright.dev` + wildcard, `playwright.azureedge.net`,
`playwright.download.prss.microsoft.com` (browser downloads),
`storage.googleapis.com`. The CDN 302-redirects Chrome-for-Testing builds
to `storage.googleapis.com`, so the redirect target must be allowed too —
the sandbox proxy blocks cross-host redirects otherwise. No install-phase
grant.
