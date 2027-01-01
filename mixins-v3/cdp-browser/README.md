# cdp-browser (v3)

Persistent Chromium exposed over the Chrome DevTools Protocol (CDP) on
`127.0.0.1`, with its profile stored on a `com.docker.sandbox/volume@1`
volume so cookies, sessions, and local storage survive sandbox restarts
and recreates.

## Build / use

Compose `cdp-browser` alongside `playwright` (`cdp-browser` declares
`requires: [playwright]`):

```yaml
kits:
  - git+https://github.com/nikcio/docker-sandboxing.git#dir=mixins-v3/playwright
  - git+https://github.com/nikcio/docker-sandboxing.git#dir=mixins-v3/cdp-browser
```

For local development, point `--kit` at the directory or build the
mixin image directly:

```bash
docker buildx build -f mixins-v3/cdp-browser/cdp-browser.yaml -t my/cdp-browser-mixin:dev mixins-v3/cdp-browser/
```

## Args

| Arg | Default | Description |
| --- | ------- | ----------- |
| `cdpPort` | `9222` | Localhost port for the CDP endpoint |
| `profileSize` | `1g` | Persistent volume size mounted at `/home/agent/.cache/cdp-browser` |
| `autoStart` | `true` | Automatically start the browser during sandbox startup |

## CLI usage

`sbx-cdp-browser` is installed at `/usr/local/bin/sbx-cdp-browser` (pure
Python 3 stdlib, no extra dependencies):

```bash
sbx-cdp-browser start [--port <p>] [--headed] [--no-sandbox]
sbx-cdp-browser stop [--port <p>] [--timeout <secs>]
sbx-cdp-browser status [--port <p>] [--json]
sbx-cdp-browser ws-url [--port <p>]
sbx-cdp-browser restart [--port <p>] [--headed] [--no-sandbox]
```

Environment overrides:

| Variable | Default | Description |
| -------- | ------- | ----------- |
| `SBX_CDP_PORT` | `9222` | Default CDP port when `--port` is omitted |
| `SBX_CDP_PROFILE_DIR` | `/home/agent/.cache/cdp-browser/profile` | Chromium `--user-data-dir` path |
| `SBX_CDP_STATE_DIR` | `/tmp/sbx-cdp-browser` | Directory for `browser-<port>.json` and `browser-<port>.log` |
| `SBX_CDP_NO_SANDBOX` | unset | Pass `--no-sandbox` when set to `1`/`true`/`yes`/`on` |

## How it works

- **Browser discovery**: prefers full Chromium (`${PLAYWRIGHT_BROWSERS_PATH:-/opt/ms-playwright}/chromium-*/chrome-linux*/chrome`, `~/.cache/ms-playwright/...`, or system `chromium`, `chromium-browser`, `google-chrome-stable`, `google-chrome`) and falls back to `chrome-headless-shell` when only the headless shell is installed.
- **Persistent profile**: declares a `com.docker.sandbox/volume@1` mount at `/home/agent/.cache/cdp-browser`. The `install` hook creates `/home/agent/.cache/cdp-browser/profile` and ensures `1000:1000` ownership without removing existing files when a volume is reattached. No `/home/agent` paths are baked into the mixin image layer.
- **Startup and shutdown**: `start` is idempotent (if `http://127.0.0.1:<port>/json/version` already responds, it prints `webSocketDebuggerUrl` and exits `0`). It launches detached with `start_new_session=True`, waits up to 15 seconds for CDP readiness, and fails fast with the log tail if the process exits early. `stop` sends `SIGTERM` to the browser process group, waits up to 10 seconds by default so cookies and SQLite databases flush cleanly, then falls back to `SIGKILL`.
- **Headed mode**: `--headed` requires both full Chromium and a `DISPLAY` server. If either is missing, `sbx-cdp-browser` fails with an explicit error instead of falling back to `chrome-headless-shell`.
- **Connect from Playwright**:

  ```js
  const browser = await chromium.connectOverCDP("http://127.0.0.1:9222");
  ```

- **Sandbox note**: `--no-sandbox` is not passed by default. In container runtimes that disable unprivileged user namespaces, enable it with `--no-sandbox` or `SBX_CDP_NO_SANDBOX=1`.
- **No extra egress**: the mixin only binds `127.0.0.1` and opens no outbound network rules.
