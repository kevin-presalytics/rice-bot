//! Vacuum node, simulation build: the firmware logic on vcan0, its hardware
//! played by the plant over `$SIM_WIRE_DIR/vacuum.sock` (ADR 0006/0007).
fn main() -> anyhow::Result<()> {
    node_common::sim::run::<vacuum_node::Vacuum>()
}
