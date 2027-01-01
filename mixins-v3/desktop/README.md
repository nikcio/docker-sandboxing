# Virtual Desktop (`desktop`)

Adds an on-demand X11 virtual desktop (`Xvnc`, `openbox`, and optional
`websockify`/`noVNC`) plus a zero-dependency Python 3 stdio MCP server
(`sbx-desktop-mcp`) so coding agents can inspect and drive headed apps without
running a desktop at boot or requiring `systemd`.

Shells stay headless by default (`DISPLAY` is not set globally). The desktop
starts lazily on the first desktop MCP tool call or when you run
`sbx-desktop start`.

## Usage

```yaml
kits:
  - source: git+https://github.com/nikcio/docker-sandboxing.git#dir=mixins-v3/desktop&ref=vX.Y.Z
```

With custom settings:

```yaml
kits:
  - source: git+https://github.com/nikcio/docker-sandboxing.git#dir=mixins-v3/desktop&ref=vX.Y.Z
    args:
      resolution: "1280x720"
      enableNoVnc: "true"
```

## Build and install arguments

| Argument | Default | Purpose |
| -------- | ------- | ------- |
| `resolution` | `1440x900` | Default `Xvnc` screen size (`WIDTHxHEIGHT`). |
| `vncPort` | `5999` | TCP port for TigerVNC inside the sandbox. |
| `noVncPort` | `6080` | TCP port for `websockify`/`noVNC` inside the sandbox. |
| `enableNoVnc` | `true` | Install and start `websockify`/`noVNC` for browser viewing. |
| `tigervncVersion` | `""` | Optional apt version pin for `tigervnc-standalone-server` (empty installs latest). |
| `openboxVersion` | `""` | Optional apt version pin for `openbox` (empty installs latest). |
| `xdotoolVersion` | `""` | Optional apt version pin for `xdotool` (empty installs latest). |
| `scrotVersion` | `""` | Optional apt version pin for `scrot` (empty installs latest). |
| `novncVersion` | `""` | Optional apt version pin for `novnc` (empty installs latest). |

`requires: [apt-get]` ensures the base image ships `apt-get`. Packages are
installed during sandbox creation (`lifecycle@1` `install` hook) so the mixin
image itself remains a small `FROM scratch` overlay. Note that on Docker
Hardened Images Debian `trixie` bases, `apt-get` pulls Debian's `python3`
(`3.13`) in place of `python-3.14`, and `novnc` also pulls `nodejs` (set
`enableNoVnc: "false"` if you do not need browser viewing).

## CLI (`sbx-desktop`)

- `sbx-desktop start` starts `Xvnc`, `openbox`, the RFB keep-awake client, and
  (when enabled) `websockify`/`noVNC`.
- `sbx-desktop stop` stops all desktop processes and removes stale lock files.
- `sbx-desktop status` reports running status and component health (exit `0` if
  running, `1` if stopped).
- `sbx-desktop info` prints display, ports, and published URLs as JSON.
- `sbx-desktop publish [novnc|vnc|PORT]` posts directly to
  `${HTTP_PROXY%/}/_sbx/api/ports` (bypassing proxy routing) to publish the
  desktop port when the runtime exposes the port publishing API.
- `sbx-desktop register-mcp` idempotently registers the `desktop` stdio MCP
  server in OpenCode (`${XDG_CONFIG_HOME:-~/.config}/opencode/opencode.json(c)`),
  Claude (`~/.claude.json`, when present), and Codex (`~/.codex/config.toml`,
  when present).

## MCP tools (`sbx-desktop-mcp`)

`screen_info`, `screenshot`, `click`, `double_click`, `right_click`, `move`,
`drag`, `scroll`, `type_text`, `key`, `windows`, `open_url`, `launch`, `wait`.

Unicode characters in `type_text` are typed via a reusable spare `xmodmap`
keycode marked with `0x10005342`. `openbox-rc.xml` disables
`rebindOnMappingNotify` so keymap updates do not stall pointer clicks.

## Capabilities and network egress

- `network-policy@1` (`install.allow`): `deb.debian.org`, `dhi.io`,
  `archive.ubuntu.com`, and `security.ubuntu.com` on ports `80` and `443` for
  `apt-get` installs at sandbox creation.
- `port@1` (`optional: true`): requests publishing container port `6080`
  (`novnc`, TCP, IPv4). If you override `noVncPort`, publish the custom port
  with `sbx-desktop publish`.
- `api@1` (`optional: true`): requests `ports.publish` with `approval: none`.
- `agent-context@1` and `agent-context@2` (`optional: true`): brief operating
  guidance reminding the agent to stay headless by default and launch the
  desktop on demand.
