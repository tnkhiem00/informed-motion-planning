# Dev/benchmark environment matching design Part I §I.1 (Ubuntu 22.04, GCC 11,
# CMake 3.22, Eigen3, OMPL C++, Python 3.10). Works on Linux, macOS (Intel and
# Apple Silicon) and Windows (WSL2) through Docker.
FROM ubuntu:22.04

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    MPLBACKEND=Agg \
    PIP_NO_CACHE_DIR=1 \
    HOME=/tmp

# C++ toolchain + libraries; libgtest-dev allows offline builds
# (-DIMP_USE_SYSTEM_GTEST=ON). ffmpeg: animation .mp4 for the demo video.
RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential cmake git ca-certificates \
        libeigen3-dev libompl-dev libgtest-dev \
        libboost-serialization-dev libboost-filesystem-dev libboost-system-dev \
        python3 python3-pip python-is-python3 \
        ffmpeg \
    && rm -rf /var/lib/apt/lists/*

COPY analysis/requirements.txt /tmp/requirements.txt
RUN pip3 install --upgrade pip \
    && pip3 install -r /tmp/requirements.txt \
    && pip3 install jupyterlab==4.6.6 ipympl==0.10.0

WORKDIR /workspace
CMD ["bash"]
