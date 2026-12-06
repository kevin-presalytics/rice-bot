//! Power node, simulation build: the firmware logic on vcan0, its hardware
//! played by the plant over `$SIM_WIRE_DIR/power.sock` (ADR 0006/0007).
fn main() -> anyhow::Result<()> {
    node_common::sim::run::<power_node::Power>()
}
