# doctor (v3)

Adds `sbx-doctor`, a pure Python 3 stdlib diagnostic CLI for checking the
health of a composed sandbox at runtime.

## Build / use

```bash
docker buildx build -f mixins-v3/doctor/doctor.yaml -t my/doctor-mixin:dev mixins-v3/doctor/
sbx run <agent> . --kit ./mixins-v3/doctor   # or the published image reference
```

In a project's `sbxenv.yaml`, add the mixin to the `kits:` list (pin
`&ref=<tag>` to a release, as the [examples](../../examples) do):

```yaml
kits:
  - git+https://github.com/nikcio/docker-sandboxing.git#dir=mixins-v3/doctor   # in-sandbox diagnostics
```

## Checks

| Group | What it verifies |
| ----- | ---------------- |
| `shell` | Non-login `bash -c` `PATH` and `LD_LIBRARY_PATH` (warns if `/opt/ms-playwright-deps/lib` exists on disk but is missing from non-login `LD_LIBRARY_PATH`), `/etc/sandbox-persistent.sh` presence/readability and `BASH_ENV`, login shell (`zsh` warning if `/etc/sandbox-persistent.sh` is not sourced), UTF-8 locale, workspace writability |
| `system` | `ulimit -n` (warns if `<= 1024`), `fs.inotify.max_user_watches` (warns if `< 65536`), `vm.max_map_count`, disk space, CPU/RAM summary, `$TERM` terminfo lookup |
| `tools` | Probes installed binaries in non-login `bash -c` (`git`, `gh`, `python3`, `node`, `pnpm`, `dotnet`, `go`, `cargo`, `rustc`, `opencode`, `playwright`, `herdr`, `sbx`, `zsh`); absent tools report `SKIP`, crashing or non-zero exits report `FAIL` |
| `browser` | If Chromium or Playwright's browser is installed under `PLAYWRIGHT_BROWSERS_PATH` (default `/opt/ms-playwright`) or on `PATH`, launches headless Chromium over `--remote-debugging-pipe` and dispatches a real CDP click (`Input.dispatchMouseEvent`) checking `e.isTrusted`; skips cleanly when absent |
| `mcp` | Discovers stdio MCP servers from `~/.config/opencode/opencode.json(c)` (legacy `.mcp.<name>` and v2 `.mcp.servers.<name>`), `~/.claude.json`, and `~/.codex/config.toml` and runs a JSON-RPC 2.0 `initialize` + `tools/list` handshake with timeout; skips cleanly when none are configured |

## Usage

```bash
sbx-doctor                        # human-readable table
sbx-doctor --json                 # structured JSON report
sbx-doctor --share                # redact keys, tokens, emails, IPs, MACs, usernames, hostnames, high-entropy strings
sbx-doctor --only shell,browser   # run selected group(s); repeatable or comma-separated
```

Exit code is `0` when no check fails (`PASS`, `WARN`, or `SKIP`) and `1` if
any check reports `FAIL`.

Set `SBX_DOCTOR_NO_SANDBOX=1` if running inside a container environment where
Chromium cannot initialize its user-namespace or SUID sandbox. Set
`SBX_DOCTOR_MCP_TIMEOUT` (seconds, default `10`) to override the MCP stdio
handshake timeout.

## How it works

- `doctor.dockerfile` stages `/usr/local/bin/sbx-doctor` into `/out/` with
  explicit `0755` directory and file modes before copying into `FROM scratch`.
- Zero external Python dependencies (stdlib only) and no `/home/agent` files.
- `test_sbx_doctor.py` holds the unit tests and is excluded from the image.
- No network policy is needed: all checks run locally.
