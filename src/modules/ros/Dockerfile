# syntax=docker/dockerfile:1
#
# ros module — the Raspberry Pi 4B environment (Ubuntu 24.04 + ROS 2 Jazzy,
# ADR 0002). Also used by the `sim` service to run Gazebo Harmonic.
#
# Build contexts:
#   default  src/modules/ros   (this module)
#   lib      src/lib           (shared crates; see compose.yaml additional_contexts)
#
# Stages:
#   dev    toolchains only — what you get with the source bind-mounted
#   build  (final) copies lib + module in and compiles/tests them, so a broken
#          shared crate fails the image build
#
# The default base is amd64 only. On an arm64 sim host (the Jetson Orin) set ROS_BASE=ros:jazzy in .env;
# the desktop packages are then installed below. Pi deploy builds come later (rust.md §8.1).
ARG ROS_BASE=osrf/ros:jazzy-desktop-full
FROM ${ROS_BASE} AS dev
ENV DEBIAN_FRONTEND=noninteractive

# Robot stack (HLD §5): Nav2 + docking, SLAM, EKF, Gazebo bridge, teleop.
# Rust side: clang/libclang for r2r's bindgen; can-utils for candump/cansend.
RUN apt-get update && apt-get install -y --no-install-recommends \
        ros-jazzy-desktop-full \
        ros-jazzy-navigation2 \
        ros-jazzy-nav2-bringup \
        ros-jazzy-opennav-docking \
        ros-jazzy-slam-toolbox \
        ros-jazzy-robot-localization \
        ros-jazzy-ros-gz \
        ros-jazzy-teleop-twist-keyboard \
        ros-jazzy-teleop-twist-joy \
        ros-jazzy-xacro \
        ros-dev-tools \
        can-utils iproute2 procps \
        clang libclang-dev pkg-config \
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

# r2r only generates bindings for these packages (big build-time saving, rust.md §3).
ENV IDL_PACKAGE_FILTER="std_msgs;geometry_msgs;sensor_msgs;nav_msgs;nav2_msgs;diagnostic_msgs;action_msgs;builtin_interfaces;unique_identifier_msgs;rosgraph_msgs;tf2_msgs;geographic_msgs;ros_gz_interfaces;visualization_msgs;slam_toolbox;ricebot_msgs"

RUN printf '%s\n' \
    'source /opt/ros/jazzy/setup.bash' \
    '[ -f /workspace/src/modules/ros/ros2_ws/install/setup.bash ] && source /workspace/src/modules/ros/ros2_ws/install/setup.bash' \
    'export PS1="\[\e[1;32m\][ros]\[\e[0m\] \w \$ "' \
    >> /home/$USERNAME/.bashrc

WORKDIR /workspace/src/modules/ros

# ---------------------------------------------------------------------------
FROM dev AS build
ARG USER_UID=1000
ARG USER_GID=1000
COPY --from=lib --chown=$USER_UID:$USER_GID . /workspace/src/lib
COPY --chown=$USER_UID:$USER_GID . /workspace/src/modules/ros
# Cache mounts: the build's registry/target live in BuildKit's cache, not in
# the image, so the runtime volumes mounted at those paths start empty (no
# copy-on-first-mount race between containers sharing a volume).
# Shared crates: host tests + prove they still build no_std for the ESP32-C6.
RUN --mount=type=cache,target=/home/dev/.cargo/registry,uid=${USER_UID},gid=${USER_GID} \
    --mount=type=cache,target=/home/dev/target,uid=${USER_UID},gid=${USER_GID} \
    cd /workspace/src/lib \
    && cargo test \
    && cargo build --target riscv32imac-unknown-none-elf
# Module crates. build.sh sources ROS and builds ricebot_msgs first, which the Rust nodes need.
RUN --mount=type=cache,target=/home/dev/.cargo/registry,uid=${USER_UID},gid=${USER_GID} \
    --mount=type=cache,target=/home/dev/target,uid=${USER_UID},gid=${USER_GID} \
    scripts/build.sh
