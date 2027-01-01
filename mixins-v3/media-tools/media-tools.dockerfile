# syntax=docker/dockerfile:1
FROM debian:trixie-slim AS build

ARG FFMPEG_VERSION_ARG=
ARG IMAGEMAGICK_VERSION_ARG=

RUN set -e; \
    install -m 0755 -d /var/lib/apt/sbx-install-lists /out/usr/local/bin /out/opt/media-tools/lib; \
    export DEBIAN_FRONTEND=noninteractive; \
    { apt-get -o Dir::State::lists=/var/lib/apt/sbx-install-lists update -qq || true; }; \
    apt_spec() { if [ -n "$2" ]; then printf '%s=%s' "$1" "$2"; else printf '%s' "$1"; fi; }; \
    apt-get -o Dir::State::lists=/var/lib/apt/sbx-install-lists install -y -qq --no-install-recommends \
      patchelf \
      "$(apt_spec ffmpeg "${FFMPEG_VERSION_ARG}")" \
      "$(apt_spec imagemagick "${IMAGEMAGICK_VERSION_ARG}")"; \
    rm -rf /var/lib/apt/sbx-install-lists; \
    for bin in ffmpeg ffprobe magick; do \
      cp -L "$(command -v "$bin")" "/out/usr/local/bin/${bin}"; \
      chmod 0755 "/out/usr/local/bin/${bin}"; \
    done; \
    if [ "$(readlink -f "$(command -v identify)")" = "$(readlink -f "$(command -v magick)")" ]; then \
      ln -s magick /out/usr/local/bin/identify; \
    else \
      cp -L "$(command -v identify)" /out/usr/local/bin/identify; \
      chmod 0755 /out/usr/local/bin/identify; \
    fi; \
    # Preserve ImageMagick 7's compiled-in config, coder modules, and data paths
    # so magick/identify resolve delegates and coders with no extra env vars.
    cp -a --parents /etc/ImageMagick-7 /usr/lib/*/ImageMagick-7* /out/; \
    if [ -d /usr/share/ImageMagick-7 ]; then cp -a --parents /usr/share/ImageMagick-7 /out/; fi; \
    # Collect the non-glibc .so closure across binaries and dynamically loaded
    # ImageMagick coder modules, then patch RUNPATH so LD_LIBRARY_PATH stays unset.
    { \
      ldd /out/usr/local/bin/ffmpeg /out/usr/local/bin/ffprobe /out/usr/local/bin/magick /out/usr/local/bin/identify; \
      find /out/usr/lib/*/ImageMagick-7* -type f -name '*.so' -exec ldd {} +; \
    } 2>/dev/null | awk '/=> \//{print $3}' | sort -u | while read -r lib; do \
      base="$(basename "$lib")"; \
      case "$base" in \
        ld-linux*|libc.so*|libm.so*|libgcc_s.so*|libstdc++.so*|libpthread.so*|libdl.so*|librt.so*|libresolv.so*|libnss_*.so*|libnsl.so*) continue ;; \
      esac; \
      [ -e "/out/opt/media-tools/lib/${base}" ] || cp -L "$lib" "/out/opt/media-tools/lib/${base}"; \
    done; \
    for lib in /out/opt/media-tools/lib/*.so*; do \
      [ -f "$lib" ] && patchelf --set-rpath '$ORIGIN' "$lib"; \
    done; \
    find /out/usr/lib/*/ImageMagick-7* -type f -name '*.so' -exec patchelf --set-rpath '/opt/media-tools/lib' {} +; \
    for bin in /out/usr/local/bin/ffmpeg /out/usr/local/bin/ffprobe /out/usr/local/bin/magick /out/usr/local/bin/identify; do \
      [ -L "$bin" ] || patchelf --set-rpath '/opt/media-tools/lib' "$bin"; \
    done; \
    /out/usr/local/bin/ffmpeg -version | head -n 1; \
    /out/usr/local/bin/ffprobe -version | head -n 1; \
    /out/usr/local/bin/magick -version | head -n 1; \
    /out/usr/local/bin/identify -version | head -n 1

FROM scratch
COPY --from=build /out/ /
