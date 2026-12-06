//! Plant side of the per-node Unix sockets (ADR 0006 §2): listen on
//! `<dir>/<node>.sock`, accept a node sim, check its `Hello`, then exchange
//! one `Tick` / `Outputs` pair per plant tick.
use std::io::{ErrorKind, Read, Write};
use std::path::{Path, PathBuf};
use std::time::Duration;

use anyhow::{Context, Result, anyhow, bail};
use ricebot_sim_wire::{FromNode, Inputs, MAX_MSG_LEN, Outputs, SCHEMA_VERSION, ToNode, socket_name};
use socket2::{Domain, SockAddr, Socket, Type};

/// How long the plant waits for a node's reply before dropping the link.
pub const REPLY_TIMEOUT: Duration = Duration::from_millis(500);

pub struct NodeLink {
    pub node_id: u8,
    pub name: &'static str,
    listener: Socket,
    conn: Option<Socket>,
    pub ticks: u64,
}

impl NodeLink {
    pub fn listen(dir: &Path, node_id: u8, name: &'static str) -> Result<NodeLink> {
        std::fs::create_dir_all(dir).with_context(|| format!("creating {}", dir.display()))?;
        let path: PathBuf = dir.join(socket_name(node_id));
        let _ = std::fs::remove_file(&path);
        let listener = Socket::new(Domain::UNIX, Type::SEQPACKET, None)?;
        listener.bind(&SockAddr::unix(&path)?).with_context(|| format!("bind {}", path.display()))?;
        listener.listen(1)?;
        listener.set_nonblocking(true)?;
        Ok(NodeLink { node_id, name, listener, conn: None, ticks: 0 })
    }

    pub fn connected(&self) -> bool {
        self.conn.is_some()
    }

    /// Accept a pending connection (non-blocking) and check its `Hello`.
    pub fn poll_accept(&mut self) -> Option<String> {
        if self.conn.is_some() {
            return None;
        }
        match self.listener.accept() {
            Ok((s, _)) => match self.handshake(s) {
                Ok(s) => {
                    self.conn = Some(s);
                    self.ticks = 0;
                    Some(format!("{} node connected", self.name))
                }
                Err(e) => Some(format!("{} node rejected: {e:#}", self.name)),
            },
            Err(e) if e.kind() == ErrorKind::WouldBlock => None,
            Err(e) => Some(format!("{} accept: {e}", self.name)),
        }
    }

    fn handshake(&self, s: Socket) -> Result<Socket> {
        s.set_nonblocking(false)?;
        s.set_read_timeout(Some(REPLY_TIMEOUT))?;
        match recv(&s)? {
            FromNode::Hello { node_id, schema_version } => {
                if node_id != self.node_id {
                    bail!("node id {node_id:#x} on the {} socket", self.name);
                }
                if schema_version != SCHEMA_VERSION {
                    bail!("sim-wire schema {schema_version}, plant has {SCHEMA_VERSION}: rebuild one side");
                }
                Ok(s)
            }
            other => Err(anyhow!("expected Hello, got {other:?}")),
        }
    }

    /// One tick: send inputs, wait for outputs. On any error the link is
    /// dropped (the node reconnects and restarts) and `None` is returned.
    pub fn exchange(&mut self, t_us: u64, inputs: Inputs) -> Option<Outputs> {
        let s = self.conn.as_ref()?;
        let res = (|| -> Result<Outputs> {
            send(s, &ToNode::Tick { t_us, inputs })?;
            match recv(s)? {
                FromNode::Outputs(o) => Ok(o),
                other => Err(anyhow!("expected Outputs, got {other:?}")),
            }
        })();
        match res {
            Ok(o) => {
                self.ticks += 1;
                Some(o)
            }
            Err(e) => {
                r2r::log_warn!("ricebot_plant", "{} node link dropped: {e:#}", self.name);
                self.conn = None;
                None
            }
        }
    }
}

fn send(s: &Socket, m: &ToNode) -> Result<()> {
    let mut buf = [0u8; MAX_MSG_LEN];
    let bytes = postcard::to_slice(m, &mut buf).map_err(|e| anyhow!("encode: {e}"))?;
    let mut w: &Socket = s;
    w.write_all(bytes)?;
    Ok(())
}

fn recv(s: &Socket) -> Result<FromNode> {
    let mut buf = [0u8; MAX_MSG_LEN];
    let mut r: &Socket = s;
    let n = r.read(&mut buf)?;
    if n == 0 {
        bail!("closed");
    }
    postcard::from_bytes(&buf[..n]).map_err(|e| anyhow!("decode: {e}"))
}
