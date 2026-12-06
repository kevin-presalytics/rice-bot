# syntax=docker/dockerfile:1
#
# models module — stand-in for the Jetson Nano 2 GB (camera + detector, no ROS).
#
# The real Nano is stuck on JetPack 4.6 = Ubuntu 18.04 + Python 3.6 +
# GStreamer 1.14, so this image uses the same userland: code written here runs
# unchanged on the Nano. No CUDA/TensorRT: inference is MOCKED in the sim;
# jetson-inference is only used on the real board.
#
# Camera input is a GStreamer pipeline:
#   real Nano:  nvarguscamerasrc (IMX219 over CSI)
#   sim:        udpsrc (RTP/H.264 streamed from the Gazebo camera) or videotestsrc
#
# Build context: src/modules/models only — nothing from src/lib is needed
# while the module is pure Python. If it ever uses a shared crate (e.g. the
# detection packet format via PyO3), add the `lib` context like ros/firmware.
FROM ubuntu:18.04 AS dev
ENV DEBIAN_FRONTEND=noninteractive LANG=C.UTF-8

RUN apt-get update && apt-get install -y --no-install-recommends \
        python3 python3-pip python3-numpy python3-opencv \
        python3-gi python3-gst-1.0 gir1.2-gstreamer-1.0 gir1.2-gst-plugins-base-1.0 \
        gstreamer1.0-tools gstreamer1.0-plugins-base gstreamer1.0-plugins-good \
        gstreamer1.0-plugins-bad gstreamer1.0-plugins-ugly gstreamer1.0-libav \
        iproute2 procps netcat-openbsd curl ca-certificates sudo less nano \
    && rm -rf /var/lib/apt/lists/*

# Non-root `dev` user with the host UID/GID, so files written into the
# bind-mounted src/ stay yours. (Ubuntu 24.04 images ship an `ubuntu` user on
# UID 1000; it is removed.) Also pre-creates the repo-shaped /workspace tree
# and the named-volume mount points so Docker does not create them root-owned.
ARG USERNAME=dev
ARG USER_UID=1000
ARG USER_GID=1000
RUN set -eu; \
    old="$(getent passwd "$USER_UID" | cut -d: -f1 || true)"; \
    if [ -n "$old" ] && [ "$old" != "$USERNAME" ]; then userdel -r "$old" 2>/dev/null || userdel "$old"; fi; \
    getent group "$USER_GID" >/dev/null || groupadd -g "$USER_GID" "$USERNAME"; \
    useradd -m -s /bin/bash -u "$USER_UID" -g "$USER_GID" "$USERNAME"; \
    echo "$USERNAME ALL=(ALL) NOPASSWD:ALL" > "/etc/sudoers.d/$USERNAME"; \
    chmod 0440 "/etc/sudoers.d/$USERNAME"; \
    install -d -o "$USER_UID" -g "$USER_GID" \
        /workspace /workspace/src /workspace/src/lib /workspace/src/modules \
        "/home/$USERNAME/.cargo" "/home/$USERNAME/.cargo/registry" "/home/$USERNAME/target"

USER $USERNAME
RUN printf '%s\n' \
    'export PS1="\[\e[1;36m\][models]\[\e[0m\] \w \$ "' \
    >> /home/$USERNAME/.bashrc

WORKDIR /workspace/src/modules/models

# ---------------------------------------------------------------------------
FROM dev AS build
ARG USER_UID=1000
ARG USER_GID=1000
COPY --chown=$USER_UID:$USER_GID . /workspace/src/modules/models
