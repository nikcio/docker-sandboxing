# playwright (v3)

Playwright + the Chromium headless shell, on the official Node image,
baked into the mixin layer at image build.

## Build / use

Add the mixin to the `kits:` list in your project's `sbxenv.yaml` (pin
`&ref=<tag>` to a release, as the [examples](../../examples) do):

```yaml
kits:
  - git+https://github.com/nikcio/docker-sandboxing.git#dir=mixins-v3/playwright   # Playwright + Chromium headless shell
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

## How it works

- Node comes from the official multi-arch `node:<version>-bookworm-slim`
  image (same base as the `node` mixin): BuildKit resolves the
  amd64/arm64/... variant per platform, and the whole `/usr/local` tree
  (node, npm, npx, corepack) plus `libatomic.so.1` ships in the layer.
  No nvm, no create-time install. When composing `playwright` alongside
  the `node` mixin, set the same `nodeVersion` on both so the later
  layer does not overwrite the pinned Node version under `/usr/local`.
- Playwright is installed globally via npm (pinned with
  `playwrightVersion` if set), then `npx playwright install --with-deps
  chromium-headless-shell` bakes the Chromium headless shell — the
  smallest browser download — with its system libraries into
  `/opt/ms-playwright`. `PLAYWRIGHT_BROWSERS_PATH=/opt/ms-playwright`
  ships as image environment, so Playwright resolves the baked browsers.
  The headless shell's shared-library closure (minus the glibc family,
  which the base owns) and the fonts/fontconfig config the build
  installed also ship in the layer, on the loader path via a
  `/etc/profile.d/` script. Additional browsers can be installed at
  runtime with `npx playwright install` using the egress below.
- The sandbox has no display server, so everything runs headless.
- The versions resolve the pinned tags at build, so the image is a
  snapshot: rebuild (or pin via the build args) to update it.

## Runtime egress

`registry.npmjs.org` + wildcard (npm package installs/updates),
`cdn.playwright.dev` + wildcard, `playwright.azureedge.net`,
`playwright.download.prss.microsoft.com` (browser downloads),
`storage.googleapis.com`. The CDN 302-redirects Chrome-for-Testing builds
to `storage.googleapis.com`, so the redirect target must be allowed too —
the sandbox proxy blocks cross-host redirects otherwise. No install-phase
grant.
