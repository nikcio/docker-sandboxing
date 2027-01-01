# vm-ergonomics (v3)

Applies baseline VM ergonomics defaults that stock sandbox base images
omit: raised open-file (`nofile`), inotify, and `vm.max_map_count`
limits; Ghostty and Kitty terminfo entries; IPv4-first address sorting
in `/etc/gai.conf`; a 600s apt dpkg lock timeout; and agent-friendly
`/etc/tmux.conf` defaults.

## Build / use

```bash
docker buildx build -f mixins-v3/vm-ergonomics/vm-ergonomics.yaml -t my/vm-ergonomics-mixin:dev mixins-v3/vm-ergonomics/
sbx run <agent> . --kit ./mixins-v3/vm-ergonomics   # or the published image reference
```

In a project's `sbxenv.yaml`, add the mixin to the `kits:` list (pin
`&ref=<tag>` to a release, as the examples do):

```yaml
kits:
  - git+https://github.com/nikcio/docker-sandboxing.git#dir=mixins-v3/vm-ergonomics
```

## Args

| Arg | Phase | Default | Description |
| --- | ----- | ------- | ----------- |
| `ncursesTermVersion` | build | *(empty = latest apt candidate)* | `ncurses-term` apt package version used to extract Ghostty and Kitty terminfo (full Debian version string) |
| `nofileSoft` | create | `"65536"` | Soft `nofile` limit written to `/etc/security/limits.d/90-sbx-ergonomics.conf` and raised in shells up to the active hard limit |
| `nofileHard` | create | `"1048576"` | Hard `nofile` limit written to `/etc/security/limits.d/90-sbx-ergonomics.conf` |
| `inotifyWatches` | create | `"524288"` | `fs.inotify.max_user_watches` written to `/etc/sysctl.d/90-sbx-ergonomics.conf` and applied best-effort on startup |
| `inotifyInstances` | create | `"1024"` | `fs.inotify.max_user_instances` written to `/etc/sysctl.d/90-sbx-ergonomics.conf` and applied best-effort on startup |
| `maxMapCount` | create | `"1048576"` | `vm.max_map_count` written to `/etc/sysctl.d/90-sbx-ergonomics.conf` and applied best-effort on startup |

## What it configures

- **Baked image layer (`FROM scratch`, no `/home/agent` files):**
  - `/usr/share/terminfo/g/ghostty` and `/usr/share/terminfo/k/kitty`,
    plus symlinks `/usr/share/terminfo/x/xterm-ghostty -> ../g/ghostty`
    and `/usr/share/terminfo/x/xterm-kitty -> ../k/kitty` (extracted from
    Debian Trixie's `ncurses-term`).
  - `/etc/apt/apt.conf.d/55-sbx-lock` setting
    `Binary::apt-get::DPkg::Lock::Timeout "600"` and
    `DPkg::Lock::Timeout "600"`.
  - `/etc/tmux.conf` setting `tmux-256color`, truecolor overrides,
    50,000-line scrollback, `escape-time 10`, `focus-events on`,
    `mouse on`, and a trimmed `update-environment`.
- **Install hook (idempotent, runs as root):**
  - Writes `/etc/security/limits.d/90-sbx-ergonomics.conf` with
    `* soft nofile` and `* hard nofile`.
  - Writes `/etc/profile.d/sbx-v3-vm-ergonomics.sh` to raise soft
    `ulimit -Sn` up to `nofileSoft` (capped at the active hard limit,
    handling `unlimited` safely without ever lowering an already-higher
    soft limit), and sources it once from `/etc/sandbox-persistent.sh`
    so non-login `bash` shells pick it up via `BASH_ENV`.
  - Appends `precedence ::ffff:0:0/96  100` to `/etc/gai.conf` if no
    active matching directive is already present, leaving existing lines
    and comments untouched.
  - Writes `/etc/sysctl.d/90-sbx-ergonomics.conf` with
    `fs.inotify.max_user_watches`, `fs.inotify.max_user_instances`, and
    `vm.max_map_count`.
- **Startup hook (best-effort, runs as root):**
  - Runs `sysctl -w` for those three keys, ignoring errors when
    `/proc/sys` is read-only.

## Runtime egress

None. `ncurses-term` is resolved at image build, and all hooks are local.
