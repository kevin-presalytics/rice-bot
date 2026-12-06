# syntax=docker/dockerfile:1
#
# firmware module — one image shared by the four ESP32-C6 node containers.
#  1. Simulation: each node's firmware logic runs as a Linux binary on
#     SocketCAN (vcan0) — "software-in-the-loop".
#  2. Hardware: cross-compile for riscv32imac-unknown-none-elf and flash with
#     espflash (pass the board's /dev/ttyACM* through when needed).
#
# Build contexts:
#   default  src/modules/firmware   (this module)
#   lib      src/lib                (shared crates)
#
# Stages: dev (toolchain only) → build (final; copies lib + module, tests, builds).
FROM ubuntu:24.04 AS dev
ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential pkg-config libudev-dev \
        can-utils iproute2 procps \
        curl ca-certificates git sudo less nano gdb \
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
# Serial access for flashing over the C6's built-in USB-JTAG.
RUN usermod -aG dialout "$USERNAME"

USER $USERNAME
ENV PATH=/home/$USERNAME/.cargo/bin:$PATH \
    CARGO_TARGET_DIR=/home/$USERNAME/target

# Rust, pinned by this module's rust-toolchain.toml.
COPY --chown=$USER_UID:$USER_GID rust-toolchain.toml /tmp/rust/rust-toolchain.toml
RUN curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs \
        | sh -s -- -y --profile minimal --default-toolchain none --no-modify-path \
    && cd /tmp/rust && rustup toolchain install \
    && rustup default "$(rustup show active-toolchain | cut -d' ' -f1)" \
    && rm -rf /tmp/rust

# Flashing tool, as a prebuilt binary (cargo-binstall) to keep builds fast.
RUN curl -L --proto '=https' --tlsv1.2 -sSf \
        https://raw.githubusercontent.com/cargo-bins/cargo-binstall/main/install-from-binstall-release.sh | bash \
    && cargo binstall -y --locked espflash \
    && rm -rf /home/$USERNAME/.cargo/registry/*

RUN printf '%s\n' \
    'export PS1="\[\e[1;33m\][fw:${NODE:-?}]\[\e[0m\] \w \$ "' \
    >> /home/$USERNAME/.bashrc

WORKDIR /workspace/src/modules/firmware

# ---------------------------------------------------------------------------
FROM dev AS build
ARG USER_UID=1000
ARG USER_GID=1000
COPY --from=lib --chown=$USER_UID:$USER_GID . /workspace/src/lib
COPY --chown=$USER_UID:$USER_GID . /workspace/src/modules/firmware
# Cache mounts: the build's registry/target live in BuildKit's cache, not in
# the image, so the runtime volumes mounted at those paths start empty (no
# copy-on-first-mount race between containers sharing a volume).
RUN --mount=type=cache,target=/home/dev/.cargo/registry,uid=${USER_UID},gid=${USER_GID} \
    --mount=type=cache,target=/home/dev/target,uid=${USER_UID},gid=${USER_GID} \
    cargo test && cargo build
