# opencode (v3)

OpenCode 2 baked into the mixin layer at image build (free models
disabled by default), the permissive opencode config merged at sandbox
creation via an install hook, sandbox MCP gateway registration at startup,
and the locale env the template images ship none of.

## Build / use

```bash
docker buildx build -f mixins-v3/opencode/opencode.yaml -t my/opencode-mixin:dev mixins-v3/opencode/
sbx run <agent> . --kit ./mixins-v3/opencode   # or the published image reference
```

In a project's `sbxenv.yaml`, add the mixin to the `kits:` list (pin
`&ref=<tag>` to a release, as the examples do):

```yaml
kits:
  - git+https://github.com/nikcio/docker-sandboxing.git#dir=mixins-v3/opencode   # OpenCode CLI + config + MCP gateway
```

Model provider mixins (`opencode-*`) work without it, because they merge
their own config into the global config file.
Composing it alongside them is still fine and is the common setup (it
ships the permissive base config and the locale env).

## Build args

| Arg | Default | Description |
| --- | ------- | ----------- |
| `opencodeVersion` | *(empty = latest)* | OpenCode version, with or without the leading `v` |
| `freeModels` | `false` | Set to `true` to enable OpenCode's free models |

Args resolve when the image builds (empty = latest upstream release);
pass them with an `args:` entry on the mixin's `kits:` line:

```yaml
kits:
  - git+https://github.com/nikcio/docker-sandboxing.git#dir=mixins-v3/opencode&ref=<tag>
    args:
      freeModels: "true"
```

## How it works

- **Install.** The official curl installer runs at image build with
  `HOME=/opt/opencode-home`, so the binary lands under `/opt` (a mixin's
  layers are an overlay on an unknown base, so its content must not
  claim `/home/agent` paths the base or the agent user owns); a symlink
  in `/usr/local/bin` puts `opencode` on PATH. No Node.js/nvm involved:
  the installer ships a standalone binary.
- **Base config.** A permissive comment-free default config
  (`autoupdate`, `share`, `permissions` — edit/bash/webfetch allowed,
  because the sandbox is the isolation boundary) is merged into
  `${XDG_CONFIG_HOME:-$HOME/.config}/opencode/opencode.json(c)` at sandbox
  creation by an install hook. Existing keys (including
  `enabled_providers`, `plugin`, or user overrides) are preserved, and
  running before agent launch avoids races with provider mixins.
- **Free models.** OpenCode's free models are hidden by default via the
  image environment (`OPENCODE_DISABLE_FREE_MODELS=1`). Set the
  `freeModels` arg to `true` to leave them enabled; an install hook then
  also adds the `opencode` provider to `enabled_providers`, so composing
  explicit provider mixins (which restrict that list) does not hide the
  free models. See
  [OpenCode's model docs](https://opencode.ai/docs/models/#free-models).
- **Locale env.** The image sets `LANG`/`LC_ALL` to `C.UTF-8`. The
  template images ship no locale env, and without it man-db's profile
  script prints `manpath: can't set the locale` on every shell start.
  `C.UTF-8` is always present on glibc, no `locale-gen` needed.
- **MCP gateway.** When the sandbox runtime injects `MCP_GATEWAY_URL`, a
  startup command registers `mcp-gateway` under `mcp.servers` in the
  global config (`~/.config/opencode/opencode.json(c)`), attaching the
  `Authorization: Bearer <MCP_SENTINEL_TOKEN_NAME>` header when
  `MCP_SENTINEL_TOKEN_NAME` is set. When `MCP_GATEWAY_URL` is unset, the
  hook is a no-op. Existing entries pointing at the same endpoint
  (including the built-in `opencode` kit's legacy `.mcp.<name>` format)
  are left untouched so platform wiring and custom entries are never
  duplicated; `mcp-gateway` itself is deep-merged on each boot so
  updated gateway URLs or tokens take effect while keeping user fields
  (such as `"disabled": true` in global or project config to opt out).

## Notes

- OpenCode's data/cache/state dirs stay at their XDG defaults under the
  agent home: the baked `/opt/opencode-home` tree is root-owned, so
  pointing the XDG environment at it would make opencode fail with
  `EACCES` on its first write.

## Runtime egress

`opencode.ai` + wildcard (installer script + latest-version metadata;
kept for agent-driven installs/updates), `registry.npmjs.org` + wildcard
(platform tarball; plugins/MCP installs at start). No install-phase
grant: the install is baked at build.
