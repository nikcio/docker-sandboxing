# syntax=docker/dockerfile:1
FROM debian:trixie-slim AS build

# Stage into /out inside a full filesystem so every parent directory lands in
# the final FROM scratch layer with explicit 0755 permissions instead of
# inheriting narrow modes from file COPY directives.
COPY desktop_mcp.py desktop_ctl.py wait_button.py /tmp/src/
COPY sbx-desktop-mcp /tmp/src/sbx-desktop-mcp
COPY openbox-rc.xml /tmp/src/openbox-rc.xml
COPY gtk-settings.ini /tmp/src/gtk-settings.ini
COPY org.freedesktop.portal.Desktop.service /tmp/src/org.freedesktop.portal.Desktop.service

RUN set -eu; \
    install -d -m 0755 \
      /out/opt/sbx-desktop \
      /out/usr/local/bin \
      /out/usr/local/share/dbus-1/services \
      /out/etc/xdg/sbx-desktop \
      /out/etc/gtk-3.0 \
      /out/etc/gtk-4.0; \
    install -m 0644 /tmp/src/desktop_mcp.py /out/opt/sbx-desktop/desktop_mcp.py; \
    install -m 0755 /tmp/src/desktop_ctl.py /out/opt/sbx-desktop/desktop_ctl.py; \
    install -m 0644 /tmp/src/wait_button.py /out/opt/sbx-desktop/wait_button.py; \
    install -m 0755 /tmp/src/sbx-desktop-mcp /out/usr/local/bin/sbx-desktop-mcp; \
    ln -s /opt/sbx-desktop/desktop_ctl.py /out/usr/local/bin/sbx-desktop; \
    install -m 0644 /tmp/src/openbox-rc.xml /out/etc/xdg/sbx-desktop/openbox-rc.xml; \
    install -m 0644 /tmp/src/gtk-settings.ini /out/etc/gtk-3.0/settings.ini; \
    install -m 0644 /tmp/src/gtk-settings.ini /out/etc/gtk-4.0/settings.ini; \
    install -m 0644 /tmp/src/org.freedesktop.portal.Desktop.service /out/usr/local/share/dbus-1/services/org.freedesktop.portal.Desktop.service

FROM scratch

ARG DESKTOP_RESOLUTION_ARG=1440x900
ARG DESKTOP_VNC_PORT_ARG=5999
ARG DESKTOP_NOVNC_PORT_ARG=6080
ARG DESKTOP_ENABLE_NOVNC_ARG=true

ENV SBX_DESKTOP_RESOLUTION=${DESKTOP_RESOLUTION_ARG} \
    SBX_DESKTOP_VNC_PORT=${DESKTOP_VNC_PORT_ARG} \
    SBX_DESKTOP_NOVNC_PORT=${DESKTOP_NOVNC_PORT_ARG} \
    SBX_DESKTOP_ENABLE_NOVNC=${DESKTOP_ENABLE_NOVNC_ARG}

COPY --from=build /out/ /
