# syntax=docker/dockerfile:1
FROM debian:trixie-slim AS build

ARG NCURSES_TERM_VERSION_ARG

RUN set -e; \
    export DEBIAN_FRONTEND=noninteractive; \
    install -m 0755 -d /var/lib/apt/sbx-lists; \
    apt-get -o Dir::State::lists=/var/lib/apt/sbx-lists update -qq; \
    NCURSES_PKG="ncurses-term"; \
    if [ -n "${NCURSES_TERM_VERSION_ARG}" ]; then \
      NCURSES_PKG="ncurses-term=${NCURSES_TERM_VERSION_ARG}"; \
    fi; \
    apt-get -o Dir::State::lists=/var/lib/apt/sbx-lists install -y -qq --no-install-recommends "${NCURSES_PKG}"; \
    rm -rf /var/lib/apt/sbx-lists; \
    find_terminfo() { \
      name="$1"; \
      first="$(printf '%s' "$name" | cut -c1)"; \
      for base in /usr/share/terminfo /lib/terminfo; do \
        if [ -f "${base}/${first}/${name}" ]; then \
          printf '%s\n' "${base}/${first}/${name}"; \
          return 0; \
        fi; \
      done; \
      return 1; \
    }; \
    GHOSTTY_TI="$(find_terminfo ghostty)" || { echo "ERROR: ghostty terminfo entry not found in ncurses-term" >&2; exit 1; }; \
    KITTY_TI="$(find_terminfo kitty)" || { echo "ERROR: kitty terminfo entry not found in ncurses-term" >&2; exit 1; }; \
    install -d -m 0755 /out/etc/apt/apt.conf.d; \
    install -d -m 0755 /out/usr/share/terminfo/g /out/usr/share/terminfo/k /out/usr/share/terminfo/x; \
    install -m 0644 "${GHOSTTY_TI}" /out/usr/share/terminfo/g/ghostty; \
    install -m 0644 "${KITTY_TI}" /out/usr/share/terminfo/k/kitty; \
    # xterm-ghostty / xterm-kitty are the default TERM values set by those
    # terminals, while Debian's ncurses-term package only ships g/ghostty and k/kitty.
    ln -s ../g/ghostty /out/usr/share/terminfo/x/xterm-ghostty; \
    ln -s ../k/kitty /out/usr/share/terminfo/x/xterm-kitty

# Stage /etc files in the build stage where parent dirs already have 0755;
# BuildKit's COPY --chmod=0644 creates missing parent dirs as 0644 in scratch.
COPY --chmod=0644 <<'EOF' /out/etc/apt/apt.conf.d/55-sbx-lock
Binary::apt-get::DPkg::Lock::Timeout "600";
DPkg::Lock::Timeout "600";
EOF

COPY --chmod=0644 <<'EOF' /out/etc/tmux.conf
set -g default-terminal "tmux-256color"
set -ga terminal-overrides ",xterm-256color:Tc,xterm-ghostty:Tc,xterm-kitty:Tc,tmux-256color:Tc"
set -g history-limit 50000
set -sg escape-time 10
set -g focus-events on
set -g mouse on
set -g update-environment "DISPLAY WAYLAND_DISPLAY XAUTHORITY SSH_AUTH_SOCK SSH_CONNECTION"
EOF

FROM scratch

COPY --from=build /out/ /
