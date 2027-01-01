# syntax=docker/dockerfile:1
FROM debian:bookworm-slim AS build

COPY sbx-job /tmp/sbx-job
# Explicitly create parent directories with 0755 so the FROM scratch overlay
# never narrows permissions on /usr, /usr/local, or /usr/local/bin.
RUN install -d -m 0755 /out/usr /out/usr/local /out/usr/local/bin \
    && install -m 0755 /tmp/sbx-job /out/usr/local/bin/sbx-job

FROM scratch
COPY --from=build /out/ /
