# playwright (v3)

Playwright + the Chromium headless shell, baked into the mixin layer at
image build. Requires the `node` mixin.

## Build / use

Add both `node` and `playwright` to the `kits:` list in your project's
`sbxenv.yaml` (pin `&ref=<tag>` to a release, as the
[examples](../../examples) do):

```yaml
kits:
  - git+https://github.com/nikcio/docker-sandboxing.git#dir=mixins-v3/node         # Node.js / PNPM
  - git+https://github.com/nikcio/docker-sandboxing.git#dir=mixins-v3/playwright   # Playwright + Chromium headless shell
```

For local development, point `--kit` at both directories —
`sbx run <agent> . --kit ./mixins-v3/node --kit ./mixins-v3/playwright` —
or build the image yourself:

```bash
docker buildx build -f mixins-v3/playwright/playwright.yaml -t my/playwright-mixin:dev mixins-v3/playwright/
```

## Build args

| Arg | Default | Description |
| --- | ------- | ----------- |
| `playwrightVersion` | `latest` | Playwright version |

## How it works

- Declares `requires: [node]`: Node.js (`node`, `npm`, `npx`, `pnpm`)
  comes from the `node` mixin instead of being duplicated in this layer.
- Playwright is installed into `/opt/playwright` (pinned with
  `playwrightVersion` if set) with `/usr/local/bin/playwright` symlinked
  to it, avoiding any collision with the `node` mixin's `/usr/local/lib`.
- `playwright install --with-deps chromium-headless-shell` bakes the
  Chromium headless shell — the smallest browser download — into
  `/opt/ms-playwright`, and `PLAYWRIGHT_BROWSERS_PATH=/opt/ms-playwright`
  ships as image environment.
- The headless shell's shared-library closure (minus the glibc/libstdc++
  family, which the base owns) ships under `/opt/ms-playwright-deps/lib`,
  with `RUNPATH` patched via `patchelf` onto every baked ELF file in
  `/opt/ms-playwright` (the browser, helper binaries, and bundled
  libraries) so Chromium runs in both login and non-login shells without
  setting `LD_LIBRARY_PATH` globally. Fonts and fontconfig config are
  copied alongside it. The browser tree is owned by the agent user, so
  additional browsers can be installed at runtime with
  `npx playwright install` using the egress below; runtime downloads are
  not patched, so launch them with
  `LD_LIBRARY_PATH=/opt/ms-playwright-deps/lib` on bases that lack
  Chromium's system libraries.
- The sandbox has no display server, so everything runs headless.
- The version resolves the pinned tag at build, so the image is a
  snapshot: rebuild (or pin via `playwrightVersion`) to update it.

## Runtime egress

`registry.npmjs.org` + wildcard (npm package installs/updates),
`cdn.playwright.dev` + wildcard, `playwright.azureedge.net`,
`playwright.download.prss.microsoft.com` (browser downloads),
`storage.googleapis.com`. The CDN 302-redirects Chrome-for-Testing builds
to `storage.googleapis.com`, so the redirect target must be allowed too —
the sandbox proxy blocks cross-host redirects otherwise. No install-phase
grant.
