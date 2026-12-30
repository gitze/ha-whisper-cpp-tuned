# https://contributors.home-assistant.io/apps/guides/dockerfile/
ARG BUILD_FROM=ghcr.io/home-assistant/base-debian:trixie-2026.12.0@sha256:f64ce2354b2f73aedf2ee1530034adeb35de738bec88d30693c3c4ce36c7e9a9
FROM ${BUILD_FROM} AS build
# github.com/gitze/whisper.cpp, branch homeserver
ARG WHISPER_COMMIT=a283284618d5c24652ff1128822a942cb2a91673
RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates cmake g++ git make
RUN git init -q /src && cd /src \
    && git fetch -q --depth 1 https://github.com/gitze/whisper.cpp "${WHISPER_COMMIT}" \
    && git checkout -q FETCH_HEAD \
    # One backend library per CPU generation, the best one is picked at start
    && cmake -B build \
        -DCMAKE_BUILD_TYPE=Release \
        -DCMAKE_BUILD_WITH_INSTALL_RPATH=ON \
        -DCMAKE_INSTALL_RPATH='$ORIGIN' \
        -DBUILD_SHARED_LIBS=ON \
        -DGGML_BACKEND_DL=ON \
        -DGGML_CPU_ALL_VARIANTS=ON \
        -DGGML_NATIVE=OFF \
        -DGGML_OPENMP=OFF \
    && cmake --build build -j"$(nproc)" --target whisper-server whisper-vad-speech-segments \
    && mkdir /app \
    && cp -a build/bin/whisper-server build/bin/whisper-vad-speech-segments /app/ \
    && find build -name '*.so*' -exec cp -a {} /app/ \; \
    && cp LICENSE /app/LICENSE.whisper.cpp \
    && strip --strip-unneeded /app/whisper-* /app/*.so*

FROM ${BUILD_FROM}
ARG WYOMING_VERSION=1.12.0 \
    HTTPX_VERSION=0.29.0
RUN apt-get update \
    && apt-get install -y --no-install-recommends netcat-traditional python3 python3-venv \
    && python3 -m venv /opt/venv \
    && /opt/venv/bin/pip install --no-cache-dir "wyoming==${WYOMING_VERSION}" "httpx==${HTTPX_VERSION}" \
    && rm -rf /var/lib/apt/lists/*
# Silero voice activity detection (MIT)
RUN curl -fsSL -o /usr/share/silero-vad.bin \
        https://huggingface.co/ggml-org/whisper-vad/resolve/9ffd54a1e1ee413ddf265af9913beaf518d1639b/ggml-silero-v6.2.0.bin \
    && echo "2aa269b785eeb53a82983a20501ddf7c1d9c48e33ab63a41391ac6c9f7fb6987  /usr/share/silero-vad.bin" | sha256sum -c
COPY --from=build /app /opt/whisper.cpp
COPY rootfs /

# The first start downloads up to 1.1 GB before the port opens
HEALTHCHECK --start-period=60m --start-interval=5s --interval=30s \
    CMD echo '{ "type": "describe" }' \
        | nc -w 1 localhost 10300 \
        | grep -q "whisper.cpp" \
        || exit 1

LABEL \
    org.opencontainers.image.title="Home Assistant App: Whisper.cpp Tuned" \
    org.opencontainers.image.description="Local speech-to-text with a tuned whisper.cpp" \
    org.opencontainers.image.source="https://github.com/gitze/ha-whisper-cpp-tuned" \
    org.opencontainers.image.licenses="MIT"
