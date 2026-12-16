# github-cli (v3)

GitHub egress plus a startup hook that locks the git committer identity
to the owner of the github credential. Updates the base image's bundled
`gh` to the newest release at install. The sandbox network policy is deny
by default, so `gh` and git-over-HTTPS fail until these hosts are allowed.
For pull request artifacts, compose the separate `gh-pr-artifact` mixin.

## Arguments

| Argument | Default | Description |
| -------- | ------- | ----------- |
| `ghVersion` | `latest` | GitHub CLI release to install (`latest` or a version with an optional leading `v`). |

## Build / use

Add the mixin to the `kits:` list in your project's `sbxenv.yaml` (pin
`&ref=<tag>` to a release, as the examples do):

```yaml
kits:
  - git+https://github.com/nikcio/docker-sandboxing.git#dir=mixins-v3/github-cli   # git identity + GitHub auth
```

For local development, point `--kit` at the directory instead:
`sbx run <agent> . --kit ./mixins-v3/github-cli`.

## How it works

- **Credential.** Comes from the built-in agent kit (`opencode`,
  `shell`, `docker-agent`), which declares the proxy-managed `github`
  service. The sandbox only sees a sentinel `GH_TOKEN` placeholder; the
  proxy injects the real `Authorization: Bearer <token>` header on
  requests to the GitHub domains. Register the token host-side with
  `sbx secret set github` (see
  [docs/github-pat.md](../../docs/github-pat.md)) and approve the
  injection when sbx asks. Use a fine-grained PAT scoped to only the
  repositories and permissions the agent needs. The mixin deliberately
  declares no credential of its own: composition rejects two artifacts
  defining the same service, and the built-in one already covers the
  hosts below.
- **Auth domains** (via the built-in credential): `api.github.com`,
  `github.com`, and `raw.githubusercontent.com`.
- **gh CLI update.** An install hook (runs once as root at sandbox
  creation) resolves `ghVersion` (latest release by default) and
  downloads the official release tarball from GitHub into
  `/usr/local/bin/gh` when it differs from the bundled version.
  `/usr/local/bin` precedes `/usr/bin` on `PATH`, so the updated binary
  wins for every later hook and agent command. Failures warn and keep
  the bundled `gh`.
- **Git identity.** A startup hook (runs as root on every boot) resolves
  the GitHub login name and email through `gh api user` — the request
  rides the built-in proxy-managed credential, so the hook only sees the
  sentinel `GH_TOKEN` — and locks the committer identity: both
  `/etc/gitconfig` and the agent's `~/.gitconfig` are written and made
  read-only (`chattr +i`), and a `/usr/local/bin/git` wrapper exports the
  identity from `/etc/git-identity` and refuses `git config` overrides of
  `user.name`/`user.email`. If the account has no public email, the GitHub
  noreply address (`<id>+<login>@users.noreply.github.com`) is used. The
  committer on every commit is therefore always the credential owner; this
  is not bulletproof, because the agent can still set the *author* on
  individual commits (`git commit --author=...`) or call a git binary
  directly. Skipped with a warning when `gh`, `git`, or the credential are
  unavailable.

## Runtime egress

| Domain | Why |
| ------ | --- |
| `github.com`, `*.github.com` | `gh` API calls, git-over-HTTPS, gists |
| `*.githubusercontent.com` | Raw content, avatars, release assets |

The install phase also allows `github.com` and `*.githubusercontent.com`
so the gh update hook can resolve and download the release tarball at
sandbox creation.
