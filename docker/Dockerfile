FROM ubuntu:24.04
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      make gcc-arm-none-eabi binutils-aarch64-linux-gnu device-tree-compiler libfdt-dev \
      python3 python3-cryptography python3-libfdt git tar ca-certificates \
    && rm -rf /var/lib/apt/lists/*
