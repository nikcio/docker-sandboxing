# syntax=docker/dockerfile:1

FROM debian:bookworm-slim AS stage
COPY sbx-cdp-browser /src/sbx-cdp-browser
# Stage explicit 0755 directories so parent paths do not inherit image defaults
# or COPY umask quirks when laid onto the target root filesystem.
RUN install -d -m 0755 /out/usr /out/usr/local /out/usr/local/bin && \
    install -m 0755 /src/sbx-cdp-browser /out/usr/local/bin/sbx-cdp-browser

FROM scratch
COPY --from=stage /out/ /
