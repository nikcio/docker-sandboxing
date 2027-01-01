# syntax=docker/dockerfile:1
FROM debian:bookworm-slim AS build

COPY sbx-doctor /tmp/sbx-doctor

# Stage into /out with explicit 0755 modes so the scratch overlay cannot
# ship restricted directory permissions onto /usr or /usr/local/bin.
RUN set -e; \
    install -d -m 0755 /out/usr /out/usr/local /out/usr/local/bin; \
    install -m 0755 /tmp/sbx-doctor /out/usr/local/bin/sbx-doctor

FROM scratch
COPY --from=build /out/ /
