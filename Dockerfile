# syntax=docker/dockerfile:1
ARG BASE_IMAGE=docker.io/library/ubuntu:24.04@sha256:562111b88caa79c71391c0c4d3c2114a7d5c35915c20561fd893cb1e07929e6b

FROM ${BASE_IMAGE} AS builder
# liboqs 0.17.0
ARG LIBOQS_REF=53cad902c0e2b9104de2497c0cf2c86d1f6a2b83
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential ca-certificates cmake git libssl-dev ninja-build \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /src
COPY docker/fetch-oqs-source.sh /usr/local/bin/
# Classic McEliece is disabled by default since liboqs 0.17.0.
# OQS_DIST_BUILD selects CPU-specific code at run time.
RUN sh /usr/local/bin/fetch-oqs-source.sh https://github.com/open-quantum-safe/liboqs.git "$LIBOQS_REF" liboqs \
    && cmake -S liboqs -B liboqs/build -GNinja -DCMAKE_BUILD_TYPE=Release \
       -DCMAKE_C_COMPILER=gcc \
       -DCMAKE_INSTALL_PREFIX=/opt/oqs -DCMAKE_INSTALL_LIBDIR=lib \
       -DBUILD_SHARED_LIBS=ON -DOQS_BUILD_ONLY_LIB=ON -DOQS_USE_OPENSSL=ON \
       -DOQS_DIST_BUILD=ON -DOQS_ENABLE_KEM_CLASSIC_MCELIECE=ON \
    && cmake --build liboqs/build && cmake --install liboqs/build
# Recorded in the metadata of every run.
RUN gcc --version | head -n 1 > /opt/oqs/compiler.txt

# speed_kem, liboqs' own benchmark. In the final image it uses the library of /opt/oqs, as Python does.
FROM builder AS speed-builder
RUN cmake -S liboqs -B liboqs/build -DOQS_BUILD_ONLY_LIB=OFF \
    && cmake --build liboqs/build --target speed_kem

FROM ${BASE_IMAGE} AS runtime
ARG LIBOQS_REF=53cad902c0e2b9104de2497c0cf2c86d1f6a2b83
ENV DEBIAN_FRONTEND=noninteractive
# upgrade: the pinned base image may lag behind the security updates of Ubuntu.
RUN apt-get update && apt-get upgrade -y && apt-get install -y --no-install-recommends \
    ca-certificates libssl3t64 python3 python3-pip python3-venv \
    && rm -rf /var/lib/apt/lists/*
COPY --from=builder /opt/oqs /opt/oqs
# Scanners cannot detect a library built from source: declare it for the SBOM.
COPY docker/liboqs.cdx.json /opt/oqs/liboqs.cdx.json
ENV OQS_INSTALL_PATH=/opt/oqs LD_LIBRARY_PATH=/opt/oqs/lib \
    CODEBENCH_LIBOQS_REF=${LIBOQS_REF} \
    PATH=/opt/codebench/venv/bin:$PATH
COPY requirements.txt requirements-dev.txt requirements-analysis.txt /opt/codebench/
RUN python3 -m venv /opt/codebench/venv \
    && pip install --no-cache-dir --require-hashes --only-binary :all: \
       -r /opt/codebench/requirements.txt -r /opt/codebench/requirements-dev.txt \
       -r /opt/codebench/requirements-analysis.txt
COPY --chmod=755 docker/check-kems.py /usr/local/bin/check-kems
COPY --chmod=755 docker/codebench /usr/local/bin/codebench
COPY --chmod=755 docker/codebench-analyze /usr/local/bin/codebench-analyze
RUN check-kems && python -c 'import oqs; assert oqs.oqs_version() == "0.17.0"'
WORKDIR /work
CMD ["bash"]

# Optional image with speed_kem: docker build --target speed.
FROM runtime AS speed
COPY --from=speed-builder /src/liboqs/build/tests/speed_kem /usr/local/bin/speed_kem

# Default target. Keep it last.
FROM runtime AS default
