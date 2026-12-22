# syntax=docker/dockerfile:1
FROM debian:bookworm-slim AS build

ARG RUST_VERSION_ARG=stable
ARG RUSTUP_PROFILE=default

RUN set -e; \
    install -m 0755 -d /var/lib/apt/sbx-install-lists; \
    export DEBIAN_FRONTEND=noninteractive; \
    { apt-get -o Dir::State::lists=/var/lib/apt/sbx-install-lists update -qq || true; }; \
    apt-get -o Dir::State::lists=/var/lib/apt/sbx-install-lists install -y -qq --no-install-recommends ca-certificates curl; \
    # The rustup home lives under /opt (not the agent home): a mixin's
    # layers are an overlay on an unknown base, so its content must not
    # claim /home/agent paths the base or the agent user owns.
    # rustup resolves the toolchain itself (stable by default) and picks
    # the platform's binaries, so there is no per-arch logic here.
    env RUSTUP_HOME=/opt/rustup CARGO_HOME=/opt/cargo bash -c 'curl -fsSL https://sh.rustup.rs | sh -s -- -y --no-modify-path --profile '"${RUSTUP_PROFILE}"' --default-toolchain '"${RUST_VERSION_ARG}"' --component rust-analyzer'; \
    ls /opt/cargo/bin/cargo >/dev/null; \
    # Stage a link to every proxy rustup installed (rustfmt/clippy ships
    # with the default profile) so the final layer exposes the same set
    # whatever the profile resolves to.
    install -m 0755 -d /out/rust-bin; \
    for f in /opt/cargo/bin/*; do ln -s "$f" "/out/rust-bin/$(basename "$f")"; done; \
    env RUSTUP_HOME=/opt/rustup CARGO_HOME=/opt/cargo PATH="/opt/cargo/bin:$PATH" cargo --version

FROM scratch

# Owned by the agent user: cargo caches/installed tools live in CARGO_HOME
# and rustup updates land in RUSTUP_HOME.
COPY --from=build --chown=1000:1000 /opt/rustup /opt/rustup
COPY --from=build --chown=1000:1000 /opt/cargo /opt/cargo
COPY --from=build /out/rust-bin/ /usr/local/bin/

COPY <<'EOF' /etc/profile.d/sbx-v3-rust.sh
export RUSTUP_HOME=/opt/rustup
export CARGO_HOME=/opt/cargo
EOF
