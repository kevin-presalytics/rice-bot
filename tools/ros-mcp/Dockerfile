# ros-mcp — lets Claude Code see and drive the ROS 2 graph (sim or robot).
#
# Runs two processes (entrypoint.sh):
#   rosbridge_server + rosapi   ws://127.0.0.1:9090   (ROS 2 Jazzy, joins the DDS graph)
#   ros-mcp (robotmcp)          http://127.0.0.1:9000/mcp   (MCP, streamable HTTP)
#
# Gazebo is reached only through the topics ricebot_sim's ros_gz_bridge exposes.
# See tools/README.md.
FROM ros:jazzy-ros-base

ENV DEBIAN_FRONTEND=noninteractive
# Message packages rosbridge needs to (de)serialise the types on our graph:
# common_interfaces come with ros-base; add Nav2 (actions) and ros_gz (/sim/bumper).
# libgl1/libglib2.0: ros-mcp depends on opencv-python (non-headless).
RUN apt-get update && apt-get install -y --no-install-recommends \
        ros-jazzy-rosbridge-server \
        ros-jazzy-nav2-msgs \
        ros-jazzy-ros-gz-interfaces \
        libgl1 libglib2.0-0t64 \
        curl ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Same uid as the ros containers, so Fast DDS shared-memory segments (ipc: host) are usable.
ARG USERNAME=dev
ARG USER_UID=1000
ARG USER_GID=1000
RUN set -eux; \
    old="$(getent passwd "$USER_UID" | cut -d: -f1 || true)"; \
    if [ -n "$old" ] && [ "$old" != "$USERNAME" ]; then userdel -r "$old" 2>/dev/null || userdel "$old"; fi; \
    getent group "$USER_GID" >/dev/null || groupadd -g "$USER_GID" "$USERNAME"; \
    useradd -m -s /bin/bash -u "$USER_UID" -g "$USER_GID" "$USERNAME"

COPY --from=ghcr.io/astral-sh/uv:0.9 /uv /usr/local/bin/uv
USER $USERNAME
WORKDIR /home/$USERNAME
# Pinned: bump deliberately (https://pypi.org/project/ros-mcp/).
ARG ROS_MCP_VERSION=3.1.2
ENV PATH=/home/$USERNAME/.local/bin:$PATH
RUN uv tool install "ros-mcp==${ROS_MCP_VERSION}"

COPY --chmod=755 entrypoint.sh /usr/local/bin/ros-mcp-entrypoint
# ros-mcp saves camera frames to ./camera/received_image.jpeg
WORKDIR /home/$USERNAME/work
ENTRYPOINT ["/usr/local/bin/ros-mcp-entrypoint"]
