# repo-clone (v3)

Clones extra GitHub repositories into the sandbox workspace at sandbox
creation, authenticated through the proxy-managed `github` service during
the install phase.

Declaration-only: no image content, nothing to build. The clone is a
`com.docker.sandbox/lifecycle@1` install hook; the hook declares
`env: [WORKSPACE_DIR, REPO_CLONE_REPOSITORIES]` explicitly — hook
environments are deny-by-default.

## Build / use

Point a sandbox at the mixin and set the `repositories` argument. The
clean way is to declare an environment argument and pass it through
(pin `&ref=<tag>` to a release, as the examples do):

```yaml
args:
  repos:
    default: "owner/api owner/docs"   # one owner/repo per line works too

kits:
  - git+https://github.com/nikcio/docker-sandboxing.git#dir=mixins-v3/repo-clone&ref=<tag>
    args:
      repositories: ${{ env.args.repos }}
```

Run `sbx env run --env-arg repos=owner/other-repo` to override the list
for one invocation.

For local development, point `--kit` at the directory instead:

```bash
sbx run <agent> . --kit ./mixins-v3/repo-clone
```

For public repositories, this mixin grants its own `github.com:443`
install-phase egress and clones without a token. For private
repositories, it declares an optional install-phase `github` credential
(`GH_TOKEN` sentinel), so the proxy injects the stored token during the
clone without conflicting with runtime `github` credentials. Compose
`github-cli` as well for runtime GitHub access and the git identity lock.

## Kit args

| Arg | Default | Description |
| --- | ------- | ----------- |
| `repositories` | *(empty)* | Repos to clone, one `owner/repo` per line (whitespace separated works too) |

Validated against an `owner/repo` pattern and passed to the install hook
through `REPO_CLONE_REPOSITORIES` (entries resolving to `.` or `..` are
rejected).

## How it works

- Runs once at sandbox creation (the lifecycle install hook). It clones
  each `owner/repo` entry shallow (`--depth 1`) into
  `$WORKSPACE_DIR/<repo-name>`.
- **Auth.** Git-over-HTTPS hits `github.com`, where the proxy injects
  the real token from the `github` secret using the mixin's install-phase
  credential. The token itself never enters the sandbox (see
  [docs/github-pat.md](../../docs/github-pat.md)). Private repositories
  the token can read clone normally; use a fine-grained PAT scoped to
  exactly the repositories you want cloned.
- **Failure tolerance.** A repository the token cannot access (or that
  does not exist) is skipped with a warning, so one bad entry never
  fails the sandbox. A failed clone leaves nothing behind (the partial
  target directory is removed), and entries that are not `owner/repo`
  are skipped. Check the creation log for `repo-clone:` lines.
- **Idempotent.** An existing directory (or symlink) with the target
  name is left untouched, so re-creating the sandbox does not clobber
  anything.
- Repositories are cloned at creation only. New entries need a sandbox
  recreate (see "Changing mixins" in
  [docs/mixins.md](../../docs/mixins.md)).

## Egress

- **Install phase:** `github.com:443` (shallow clone during sandbox
  creation).
- **Runtime phase:** none of its own (compose `github-cli` for runtime
  GitHub access).
