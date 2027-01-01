# Mixins

The premade mixins in this repo each add exactly one capability area to the sandbox: network egress rules, environment settings, tools, and a note for the agent. The sandbox network policy is deny by default, and the union of the composed mixins' rules is the only outbound traffic. Drop the mixin lines your project doesn't need from the `kits:` list in your `sbxenv.yaml`.

## Toolchains and tools

Every toolchain mixin (`node`, `dotnet`, `go`, `rust`) and the tool mixins (`playwright`, `sbx`, `nikcio-openapi-codegen`, `opencode`, `opencode-image-paste`) bake their tools into the mixin image when it is built, so every sandbox starts with the toolchain present — no install step runs at sandbox creation. The built-in Docker template image (`docker/sandbox-templates:opencode-docker`, which the built-in `opencode` agent runs on) ships no stack toolchain, so those stack mixins do the install. Python (`python3`, `pip`, `uv`) and `gh` already ship with the base image, so the `python` mixin only opens the PyPI egress, the `github-cli` mixin adds git identity, GitHub egress, and an install hook that refreshes `gh` to the latest release, and the GitHub CLI extension mixins (`gh-pr-artifact`, `gh-aw`, `gh-stack`, `gh-skyline`) install their extensions and agent skills at startup. Compose, for example, the `node` mixin and the sandbox gets a working Node.js + pnpm toolchain.

Rules of thumb:

- Toolchains land under `/opt` (or `/usr/local` for Node) with binaries on `/usr/local/bin` and profile scripts/image env where needed (`DOTNET_ROOT`, rustup, `${HOME}/go/bin`).
- Installs run at image build, except lifecycle hooks that need the created sandbox (cloning repos, refreshing a tool shipped in the base image). At runtime each mixin grants exactly the egress its tools need (download hosts, docs hosts); the union of the composed mixins' `runtime:` rules is the sandbox's outbound policy.
- When the agent hits a blocked host at runtime, check `sbx policy log` and add the host to the owning mixin (see [troubleshooting.md](troubleshooting.md)).

## Version arguments

Every mixin that installs software declares its version arguments in its `<name>.yaml` (`args:` block) and defaults to the latest version (upstream release, or the distro's latest apt package for apt installs) when no value is supplied. Most values are passed as build arguments when the mixin image is built; args read by lifecycle hooks (such as `ghVersion`, `ghPrArtifactVersion`, `ghAwVersion`, `ghStackVersion`, and `ghSkylineVersion`) apply at sandbox creation. Pin a version in `sbxenv.yaml` with an `args:` entry on the mixin's `kits:` item:

```yaml
kits:
  - source: git+https://github.com/nikcio/docker-sandboxing.git#dir=mixins-v3/node&ref=v3.1.2
    args:
      pnpmVersion: "10"
```

Leave the argument out to use the mixin's default (most mixins require a non-empty value if the argument is set). Which arguments a mixin takes is listed in its `mixins-v3/<mixin>/<mixin>.yaml` (`args:` block) and README. Version changes only apply to **new** sandboxes.

## Catalog

| Mixin | Adds |
| ----- | ---- |
| `opencode` | OpenCode itself: the OpenCode CLI baked into the mixin image at build (`opencodeVersion` arg, empty = latest), free models disabled by default (`freeModels` arg enables them and the `opencode` provider), permissive OpenCode config (edit/bash/webfetch allowed, because the sandbox is the isolation boundary) dropped into the global config layer, the sandbox MCP gateway registered as an OpenCode MCP server when `MCP_GATEWAY_URL` is set, and the locale env. All `opencode-*` provider mixins also work without it |
| `opencode-image-paste` | Purely a workaround because OpenCode's built-in clipboard image paste does not work in Docker Sandboxes: bakes a local TUI plugin (`sbx-image-paste`) into the mixin image at build and links it into `${XDG_CONFIG_HOME:-~/.config}/opencode/plugins` at startup to paste PNG screenshots from Docker Sandboxes' clipboard bridge as attachments on **Ctrl+Alt+V** (enable `clipboard.imagePaste` on the host; see the mixin's README) |
| `env-guard` | Workspace `.env` guard: removes `.env` files (clone mode) or refuses to start (direct mode). Optional, but the examples compose it |
| `opencode-go` | OpenCode Go model provider (OpenCode account sign-in via `/connect`, provider config merged into the global opencode config, OpenCode Console/inference hosts) |
| `opencode-chatgpt` | OpenAI ChatGPT model provider (ChatGPT plan sign-in via `/connect`, provider config merged into the global opencode config, OpenAI/ChatGPT hosts) |
| `opencode-google-ai` | Google AI Ultra model provider (Google sign-in via `/connect`, provider config merged into the global opencode config, Google OAuth/Gemini hosts) |
| `opencode-copilot` | GitHub Copilot model provider (OAuth device-flow sign-in via `/connect`, provider config merged into the global opencode config, GitHub/Copilot API egress; see [copilot-setup.md](copilot-setup.md)) |
| `opencode-zeldoc` | Zeldoc.ai model provider (proxy-managed `zeldoc` key, provider config merged into the global opencode config, Zeldoc hosts) |
| `opencode-openai-api` | OpenAI API model provider (proxy-managed `openai` key, provider config merged into the global opencode config, OpenAI API host) |
| `opencode-anthropic-api` | Anthropic Claude model provider (proxy-managed `anthropic` key, provider config merged into the global opencode config, Anthropic API host) |
| `opencode-google-gemini-api` | Google Gemini API model provider (proxy-managed `google` key, provider config merged into the global opencode config, Gemini API host) |
| `opencode-openrouter` | OpenRouter model provider (proxy-managed `openrouter` key, provider config merged into the global opencode config, OpenRouter host) |
| `github-auth` | Proxy-managed runtime `github` credential (`GH_TOKEN` sentinel) + literal inject-host egress for workloads without a built-in `github` credential (`shell`, `claude`, `codex`, etc.); omit on `opencode`/`copilot`/`docker-agent` (see [github-pat.md](github-pat.md)) |
| `github-cli` | git-identity setup (locks the committer to the github credential owner) + gh/git-over-HTTPS egress + updates `gh` to the newest release at install (`ghVersion` arg); `gh` ships with the base image; GitHub auth rides the built-in agent's proxy-managed `github` credential (see [github-pat.md](github-pat.md)) |
| `gh-aw` | Installs the [`gh-aw`](https://github.com/github/gh-aw) GitHub CLI extension and `agentic-workflows` agent skill at startup for GitHub Agentic Workflows (`ghAwVersion` arg) + GitHub egress; `gh` ships with the base image |
| `gh-pr-artifact` | Installs the [`gh-pr-artifact`](https://github.com/github/gh-pr-artifact) GitHub CLI extension and agent skill at startup for pull request artifacts (`ghPrArtifactVersion` arg) + GitHub egress; `gh` ships with the base image |
| `gh-skyline` | Installs the [`gh-skyline`](https://github.com/github/gh-skyline) GitHub CLI extension at startup for 3D-printable contribution skylines (`ghSkylineVersion` arg) + GitHub egress; `gh` ships with the base image |
| `gh-stack` | Installs the [`gh-stack`](https://github.com/github/gh-stack) GitHub CLI extension and agent skill at startup for stacked pull requests (`ghStackVersion` arg) + GitHub egress; `gh` ships with the base image |
| `repo-clone` | Clones extra GitHub repositories (from the `repositories` kit argument) into the workspace at creation, via the built-in proxy-managed `github` credential; repos the token cannot access are skipped with a warning (see the mixin's README) |
| `uniform` | Uniform DXP egress: docs site, dashboard + Management API (uniform.app), Edge Delivery API (uniform.global, incl. EU + image CDN), proxy-managed `x-api-key` auth (see [uniform-api-key.md](uniform-api-key.md)) |
| `omnium` | Omnium OMS/e-commerce egress: REST API hosts (production/test/dev, each with Swagger), tech docs, proxy-managed `Authorization: Bearer` auth (see [omnium-api-key.md](omnium-api-key.md)) |
| `node` | Node.js toolchain (official multi-arch Node image + pnpm, baked into the mixin image at build) + npm ecosystem egress: npm registry (pnpm/npm/npx), pnpm.io docs; pnpm installs gated to versions published ≥24h ago |
| `openapi-ts` | openapi-ts.dev docs egress for the openapi-typescript + openapi-fetch packages |
| `dotnet` | .NET/NuGet egress + telemetry opt-out; the .NET SDK (official multi-arch SDK image) baked into the mixin image at build |
| `nikcio-openapi-codegen` | Installs the openapi-code-generator .NET global tool (`Nikcio.OpenApiCodeGen`, the `openapi-codegen` CLI) + openapi.nikcio.com docs egress; needs `dotnet`; ensures the SDK first |
| `python` | PyPI index + package files egress (uv/pip) + python.org docs; Python, pip, and uv ship with the base image, so this mixin installs nothing |
| `go` | Go toolchain (official toolchain, baked into the mixin image at build) + egress: module proxy + checksum DB (`go get`/`go install`, GOTOOLCHAIN toolchain downloads), dl.google.com (go.dev/dl artifacts), go.dev/golang.org docs |
| `rust` | Rust toolchain (rustup-managed, baked into the mixin image at build) + egress: crates.io index/API + package CDN (cargo), static.rust-lang.org (rustup), rust-lang.org + docs.rs docs |
| `docker-hub` | Docker Hub registry egress for the in-sandbox Docker engine |
| `gcr` | Google Container Registry egress for the in-sandbox Docker engine |
| `ghcr` | GitHub Container Registry egress for the in-sandbox Docker engine |
| `mcr` | Microsoft Container Registry egress for the in-sandbox Docker engine |
| `playwright` | Playwright + the Chromium headless shell (smallest download), baked into the mixin image at build |
| `sbx` | The `sbx` CLI inside the sandbox for kit authoring (validate/inspect/pack), baked into the mixin image at build |
| `zsh` | zsh + Oh My Zsh for the agent user (login shell set to zsh), baked into the mixin image at build |
| `herdr` | The [Herdr](https://herdr.dev) CLI, the agent runtime: a background server that owns the agents' terminals, so agents keep working when you detach and can be resumed from any machine; baked into the mixin image at build |
| `agent-tools` | Common CLI utilities (`fd`, `delta`, `just`, `hyperfine`, `git-lfs`, `tokei`, `sqlite3`, `rsync`, `file`, `bc`) baked into the mixin image at build with private `RUNPATH` libs |
| `media-tools` | Media CLI utilities (`ffmpeg`, `ffprobe`, ImageMagick 7 `magick` and `identify`) baked into the mixin image at build with coder modules and private `RUNPATH` libs |
| `bun` | [Bun](https://bun.sh) runtime and package manager (`bun`, `bunx`) baked from the official `oven/bun` image at build + npm/bun.sh/GitHub egress |
| `vite-plus` | [Vite+](https://viteplus.dev) CLI (`vp`, `vpx`, `vpr`) installed into `/opt/vite-plus` via the official installer at build + npm/viteplus.dev/GitHub egress |
| `open-egress` | Allows all outbound domains (the `**` rule) and replaces the deny by default baseline; local deny rules and org policy still take precedence. Opt-in: the examples do not compose it |

Network hosts per mixin are listed in each `mixins-v3/<area>/<area>.yaml` (the `network-policy` capability), and each mixin ships a `mixins-v3/<area>/README.md` with usage and details.

## Common sets

| Project | Keep these kit lines |
| ------- | -------------------- |
| Full stack (.NET + Node + Docker + browser tests) | all lines in the example |
| Node only | `opencode`, `env-guard`, `opencode-zeldoc`, `github-cli`, `node` |
| .NET only | `opencode`, `env-guard`, `opencode-zeldoc`, `github-cli`, `dotnet` |
| .NET + OpenAPI codegen (C# models) | `opencode`, `env-guard`, `opencode-zeldoc`, `github-cli`, `dotnet`, `nikcio-openapi-codegen` |
| Python only | `opencode`, `env-guard`, `opencode-zeldoc`, `github-cli`, `python` |
| Go only | `opencode`, `env-guard`, `opencode-zeldoc`, `github-cli`, `go` |
| Rust only | `opencode`, `env-guard`, `opencode-zeldoc`, `github-cli`, `rust` |
| Node + typed API client (openapi-typescript) | `opencode`, `env-guard`, `opencode-zeldoc`, `github-cli`, `node`, `openapi-ts` |
| Node + in-sandbox Docker | `opencode`, `env-guard`, `opencode-zeldoc`, `github-cli`, `node`, `docker-hub` |
| Node frontend with Uniform | `opencode`, `env-guard`, `opencode-zeldoc`, `github-cli`, `node`, `uniform` |
| Browser automation | `opencode`, `env-guard`, `opencode-zeldoc`, `github-cli`, `node`, `playwright` |

Notes:

- Model providers (`opencode-*`) manage their own config, so the `opencode` mixin is not required for them. `env-guard` (the no-.env policy) is optional.
- Compose a registry mixin (`docker-hub`, `gcr`, `ghcr`, `mcr`) per registry the in-sandbox Docker engine pulls from.
- Every set should include at least one model provider.
- Add `gh-pr-artifact` when the agent should publish or inspect pull request artifacts with `gh pr-artifact`.
- Add `gh-aw` when the agent should author or compile GitHub Agentic Workflows, `gh-stack` when it should manage stacked pull requests with `gh stack`, or `gh-skyline` when it should generate contribution skylines with `gh skyline`.
- Add `opencode-image-paste` when screenshots should be pasted into the OpenCode TUI from the host clipboard (enable `clipboard.imagePaste` on the host first).

## Model providers

Pick the providers you use. Sign-in providers need no secret; API-key providers declare a required host secret and inject it through the proxy (the sandbox never sees the real key).

| Provider mixin | Connection | Host secret |
| -------------- | ---------- | ----------- |
| `opencode-go` | OpenCode account sign-in | none |
| `opencode-chatgpt` | ChatGPT plan sign-in | none |
| `opencode-google-ai` | Google AI Ultra sign-in | none |
| `opencode-copilot` | GitHub device-flow sign-in | none |
| `opencode-zeldoc` | API key | `sbx secret set zeldoc` |
| `opencode-openai-api` | API key | `sbx secret set openai` |
| `opencode-anthropic-api` | API key | `sbx secret set anthropic` |
| `opencode-google-gemini-api` | API key | `sbx secret set google` |
| `opencode-openrouter` | API key | `sbx secret set openrouter` |

Use either the sign-in mixin or the API-key mixin for the same provider, not both (`opencode-chatgpt`/`opencode-openai-api` share `api.openai.com` and the `openai` provider ID; `opencode-google-ai`/`opencode-google-gemini-api` share `generativelanguage.googleapis.com`, where proxy-injected keys interfere with sign-in tokens). Sign-in providers connect inside the sandbox with `/connect`; API-key providers work once the host secret is set.

Provider mixins manage their own config: each runs a startup command that merges its keys (`enabled_providers`, and for Zeldoc the `plugin` list) straight into the global `~/.config/opencode/opencode.json(c)`, creating the file if it does not exist. That means they work standalone (opencode installed by any means), no `opencode` mixin required:

- `enabled_providers` entries are unioned. Compose multiple provider mixins and all stay selectable with `/models` (each startup command only touches its own keys).
- No provider mixin sets the default model; the project-level `opencode.jsonc` owns it. Commit one in the repo root (see [project-kit.md](project-kit.md)), e.g. `"model": "zeldoc/zdev"` or `"model": "github-copilot/<model-id>"`; without it opencode falls back to its own default, and `/models` always works per session.

Swapping providers (or changing any mixin) only applies to new sandboxes; see "Changing mixins" below.

## Changing mixins

Kit changes only apply to new sandboxes:

```bash
sbx rm <sandbox-name>
sbx env run
```

Need something specific to your project (a private feed, env vars, an agent note)? Add an in-project kit; see [project-kit.md](project-kit.md).
