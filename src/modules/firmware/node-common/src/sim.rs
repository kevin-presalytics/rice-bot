//! Linux runtime for a simulated node (ADR 0006, ADR 0007).
//!
//! - **Hardware link:** a `SOCK_SEQPACKET` Unix socket to the plant
//!   (`$SIM_WIRE_DIR/<node>.sock`, default `/run/ricebot/sim-wires`). The
//!   node connects (retrying until the plant is up), sends `Hello`, then for
//!   every plant tick receives `Tick { t_us, inputs }`, runs one step, and
//!   replies with its outputs.
//! - **CAN:** SocketCAN on `$CAN_IFACE` (default `vcan0`; `none` = detached), non-blocking,
//!   drained at every tick. Stands in for the TWAI peripheral + transceiver.
//! - **Time:** only the tick's `t_us` (sim time). No wall clock is read.
use std::io::{ErrorKind, Read, Write};
use std::path::PathBuf;
use std::time::Duration;

use anyhow::{Context, Result, anyhow, bail};
use embedded_can::{Frame as _, Id, StandardId};
use ricebot_can::Frame;
use ricebot_sim_wire::{FromNode, Inputs, MAX_MSG_LEN, Outputs, SCHEMA_VERSION, ToNode};
use socketcan::{CanFrame, CanSocket, Socket};

use crate::{NodeLogic, Runner};

/// How a node's IO types map onto the wire enums.
pub trait SimIo: NodeLogic {
    fn inputs(i: Inputs) -> Option<Self::In>;
    fn outputs(o: Self::Out) -> Outputs;
}

fn to_socketcan(f: &Frame) -> Result<CanFrame> {
    let id = StandardId::new(f.id).ok_or_else(|| anyhow!("bad id {:#x}", f.id))?;
    CanFrame::new(id, f.payload()).ok_or_else(|| anyhow!("bad frame"))
}

fn from_socketcan(f: &CanFrame) -> Option<Frame> {
    match f.id() {
        Id::Standard(s) => Frame::new(s.as_raw(), f.data()),
        Id::Extended(_) => None,
    }
}

/// `SOCK_SEQPACKET` client (std has no seqpacket type; `socket2` does).
struct Wire {
    sock: socket2::Socket,
}

impl Wire {
    fn connect(path: &PathBuf) -> std::io::Result<Wire> {
        let sock = socket2::Socket::new(socket2::Domain::UNIX, socket2::Type::SEQPACKET, None)?;
        sock.connect(&socket2::SockAddr::unix(path)?)?;
        Ok(Wire { sock })
    }

    fn send(&self, msg: &FromNode) -> Result<()> {
        let mut buf = [0u8; MAX_MSG_LEN];
        let bytes = postcard::to_slice(msg, &mut buf).map_err(|e| anyhow!("encode: {e}"))?;
        (&self.sock).write_all(bytes).context("send to plant")?;
        Ok(())
    }

    /// Blocking receive of one message. `Ok(None)` = plant closed the link.
    fn recv(&self) -> Result<Option<ToNode>> {
        let mut buf = [0u8; MAX_MSG_LEN];
        let n = (&self.sock).read(&mut buf).context("recv from plant")?;
        if n == 0 {
            return Ok(None);
        }
        Ok(Some(postcard::from_bytes(&buf[..n]).map_err(|e| anyhow!("decode: {e}"))?))
    }
}

/// Run a simulated node until killed.
pub fn run<L: SimIo + Default>() -> Result<()> {
    let node = L::ID;
    let iface = std::env::var("CAN_IFACE").unwrap_or_else(|_| "vcan0".into());
    let dir = std::env::var("SIM_WIRE_DIR").unwrap_or_else(|_| ricebot_sim_wire::DEFAULT_DIR.into());
    let path = PathBuf::from(dir).join(ricebot_sim_wire::socket_name(node as u8));

    // `CAN_IFACE=none`: bus detached (cable unplugged). For testing the plant
    // link alone; the node then sees no Pi and stays disarmed.
    let can = if iface == "none" {
        None
    } else {
        let s = CanSocket::open(&iface).with_context(|| {
            format!("opening {iface}: did you run scripts/vcan-up.sh on the host?")
        })?;
        s.set_nonblocking(true)?;
        Some(s)
    };
    eprintln!("[{}] CAN on {iface}; plant socket {}", node.name(), path.display());

    let git_hash = option_env!("RICEBOT_GIT_HASH")
        .and_then(|h| u32::from_str_radix(h.get(..8).unwrap_or(h), 16).ok())
        .unwrap_or(0);

    loop {
        let wire = loop {
            match Wire::connect(&path) {
                Ok(w) => break w,
                Err(_) => std::thread::sleep(Duration::from_millis(200)),
            }
        };
        wire.send(&FromNode::Hello { node_id: node as u8, schema_version: SCHEMA_VERSION })?;
        eprintln!("[{}] connected to the plant", node.name());
        // Each plant connection is a power-on from the firmware's point of
        // view: sim time starts again with the plant, so the node restarts too.
        let mut runner = Runner::new(L::default());
        runner.core.git_hash = git_hash;
        match serve(&wire, can.as_ref(), &mut runner) {
            Ok(()) => eprintln!("[{}] plant closed the connection; reconnecting", node.name()),
            Err(e) => eprintln!("[{}] link error: {e:#}; reconnecting", node.name()),
        }
    }
}

fn serve<L: SimIo>(wire: &Wire, can: Option<&CanSocket>, runner: &mut Runner<L>) -> Result<()> {
    loop {
        let Some(msg) = wire.recv()? else { return Ok(()) };
        let ToNode::Tick { t_us, inputs } = msg;
        let Some(inputs) = L::inputs(inputs) else { bail!("plant sent inputs for another node") };

        while let Some(can) = can {
            match can.read_frame() {
                Ok(f) => {
                    if let Some(f) = from_socketcan(&f) {
                        runner.rx(&f, t_us);
                    }
                }
                Err(e) if e.kind() == ErrorKind::WouldBlock => break,
                Err(e) => return Err(e).context("CAN read"),
            }
        }

        let out = runner.step(t_us, &inputs);

        while let Some(f) = runner.pop_tx() {
            let Some(can) = can else { continue };
            match can.write_frame(&to_socketcan(&f)?) {
                Ok(()) => {}
                // TX queue full (ENOBUFS): count it like a TWAI TX error.
                Err(e) if e.raw_os_error() == Some(105) || e.kind() == ErrorKind::WouldBlock => {
                    runner.core.tx_err = runner.core.tx_err.saturating_add(1);
                }
                Err(e) => return Err(e).context("CAN write"),
            }
        }

        wire.send(&FromNode::Outputs(L::outputs(out)))?;
    }
}

