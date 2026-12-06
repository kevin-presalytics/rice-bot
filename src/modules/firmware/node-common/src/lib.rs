//! Logic shared by every Rice-Bot node (firmware-requirements.md §1).
//!
//! The core is `no_std`, heap-free and hardware-free, so it runs unchanged on
//! the ESP32-C6 and in the simulation containers (ADR 0006/0007):
//!
//! - **Time is an input** (C9): every call takes `now_us`, microseconds since
//!   boot. The ESP32 build passes its hardware timer; the sim passes the
//!   plant's tick time.
//! - **Hardware is an IO snapshot** (C10, ADR 0007 §2): each node's
//!   [`NodeLogic::step`] takes a `*Inputs` struct and returns `*Outputs`
//!   (`ricebot-sim-wire`).
//! - [`Core`] does what every node does the same way: `HEARTBEAT` (C3),
//!   `BOOT_INFO` (C4), the `ESTOP` latch and re-arm rule (C6), `SYSTEM_STATE`
//!   freshness (D10/V6), and the outgoing frame queue.
//!
//! The `sim` feature adds the Linux runtime ([`sim`]): SocketCAN + the plant
//! socket.
#![cfg_attr(not(feature = "sim"), no_std)]

use ricebot_can::{
    BootInfo, Estop, EstopReason, Freshness, Frame, Heartbeat, Message, NodeId, NodeState,
    ResetReason, SeqCounter, SystemStateMode,
};

#[cfg(feature = "sim")]
pub mod sim;

/// Heartbeat period (C3: 10 Hz).
pub const HEARTBEAT_PERIOD_US: u64 = 100_000;
/// `SYSTEM_STATE` older than this counts as "not armed" (can-protocol §4).
pub const SYSTEM_STATE_TIMEOUT_US: u64 = 300_000;
/// A peer whose heartbeat is older than this is considered lost.
pub const HEARTBEAT_TIMEOUT_US: u64 = 300_000;
/// Firmware version reported in `BOOT_INFO`.
pub const FW_VERSION: (u8, u8, u8) = (0, 1, 0);

/// Fixed-capacity FIFO of outgoing frames (no heap). When full, the oldest
/// frame is dropped and counted, like a TWAI TX queue overflow.
pub struct TxQueue<const N: usize> {
    buf: [Frame; N],
    head: usize,
    len: usize,
    pub dropped: u32,
}

impl<const N: usize> TxQueue<N> {
    pub const fn new() -> Self {
        Self { buf: [Frame { id: 0, len: 0, data: [0; 8] }; N], head: 0, len: 0, dropped: 0 }
    }

    pub fn push(&mut self, f: Frame) {
        if self.len == N {
            self.head = (self.head + 1) % N;
            self.len -= 1;
            self.dropped = self.dropped.wrapping_add(1);
        }
        self.buf[(self.head + self.len) % N] = f;
        self.len += 1;
    }

    pub fn pop(&mut self) -> Option<Frame> {
        if self.len == 0 {
            return None;
        }
        let f = self.buf[self.head];
        self.head = (self.head + 1) % N;
        self.len -= 1;
        Some(f)
    }

    pub fn len(&self) -> usize {
        self.len
    }

    pub fn is_empty(&self) -> bool {
        self.len == 0
    }
}

impl<const N: usize> Default for TxQueue<N> {
    fn default() -> Self {
        Self::new()
    }
}

/// Latest `SYSTEM_STATE` from the Pi.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct SystemView {
    pub mode: u8,
    pub armed: bool,
    pub docking: bool,
    pub toe_kick_approach: bool,
}

/// What every node does the same way.
pub struct Core {
    pub node: NodeId,
    hb_seq: u8,
    next_hb_us: u64,
    boot_sent: bool,
    pub reset_reason: ResetReason,
    pub git_hash: u32,
    /// BOOT until the node logic reports its peripherals OK (C12).
    pub state: NodeState,
    // ESTOP latch (C6).
    estop_latched: bool,
    saw_disarm_since_latch: bool,
    // SYSTEM_STATE.
    sys: Option<SystemView>,
    sys_rx_us: u64,
    sys_fresh: Freshness,
    // Pi heartbeat.
    pi_hb_us: Option<u64>,
    /// TWAI error counters, reported in the heartbeat (C7).
    pub tx_err: u8,
    pub rx_err: u8,
    pub tx: TxQueue<32>,
}

impl Core {
    pub const fn new(node: NodeId) -> Self {
        Self {
            node,
            hb_seq: 0,
            next_hb_us: 0,
            boot_sent: false,
            reset_reason: ResetReason::PowerOn,
            git_hash: 0,
            state: NodeState::Boot,
            estop_latched: false,
            saw_disarm_since_latch: false,
            sys: None,
            sys_rx_us: 0,
            sys_fresh: Freshness::new(),
            pi_hb_us: None,
            tx_err: 0,
            rx_err: 0,
            tx: TxQueue::new(),
        }
    }

    pub fn send(&mut self, f: Frame) {
        self.tx.push(f);
    }

    /// Handle the messages every node cares about. Called for every decoded
    /// frame before the node logic sees it.
    pub fn on_message(&mut self, msg: &Message, now_us: u64) {
        match msg {
            Message::Estop(m) if m.active() != 0 => {
                if !self.estop_latched {
                    self.estop_latched = true;
                    self.saw_disarm_since_latch = false;
                }
            }
            Message::SystemState(m) => {
                if !self.sys_fresh.accept(m.seq()) {
                    return;
                }
                let armed = m.armed() != 0;
                if self.estop_latched {
                    if !armed {
                        self.saw_disarm_since_latch = true;
                    } else if self.saw_disarm_since_latch {
                        self.estop_latched = false; // re-armed: armed went 0 -> 1
                    }
                }
                self.sys = Some(SystemView {
                    mode: m.mode_raw_val(),
                    armed,
                    docking: m.docking(),
                    toe_kick_approach: m.toe_kick_approach(),
                });
                self.sys_rx_us = now_us;
            }
            Message::Heartbeat { node: NodeId::Pi, .. } => self.pi_hb_us = Some(now_us),
            _ => {}
        }
    }

    pub fn estop_latched(&self) -> bool {
        self.estop_latched
    }

    /// Fresh `SYSTEM_STATE`, if any.
    pub fn system(&self, now_us: u64) -> Option<SystemView> {
        self.sys.filter(|_| now_us.saturating_sub(self.sys_rx_us) <= SYSTEM_STATE_TIMEOUT_US)
    }

    /// Motion / actuators allowed: fresh `SYSTEM_STATE` with `armed`, and no
    /// latched e-stop (C6, D10, V6).
    pub fn armed(&self, now_us: u64) -> bool {
        !self.estop_latched && self.system(now_us).is_some_and(|s| s.armed)
    }

    /// `true` once the Pi's heartbeat was seen and then went silent.
    pub fn pi_lost(&self, now_us: u64) -> bool {
        self.pi_hb_us.is_some_and(|t| now_us.saturating_sub(t) > HEARTBEAT_TIMEOUT_US)
    }

    pub fn pi_seen(&self) -> bool {
        self.pi_hb_us.is_some()
    }

    /// Periodic work: heartbeat (C3) and the one-time `BOOT_INFO` (C4).
    pub fn tick(&mut self, now_us: u64) {
        if !self.boot_sent {
            self.boot_sent = true;
            let info = BootInfo {
                fw_major: FW_VERSION.0,
                fw_minor: FW_VERSION.1,
                fw_patch: FW_VERSION.2,
                git_hash: self.git_hash,
                reset_reason: self.reset_reason,
            };
            if let Some(f) = info.encode(self.node) {
                self.send(f);
            }
            self.next_hb_us = now_us;
        }
        if now_us >= self.next_hb_us {
            let hb = Heartbeat {
                state: self.state,
                uptime_ms: (now_us / 1000) as u32,
                tx_err: self.tx_err,
                rx_err: self.rx_err,
                seq: self.hb_seq,
            };
            self.hb_seq = self.hb_seq.wrapping_add(1);
            self.send(hb.encode(self.node));
            // Keep the 10 Hz grid; skip missed slots rather than bursting.
            self.next_hb_us += HEARTBEAT_PERIOD_US;
            if self.next_hb_us <= now_us {
                self.next_hb_us = now_us + HEARTBEAT_PERIOD_US;
            }
        }
    }

    /// Build an `ESTOP` frame from this node.
    pub fn estop_frame(&self, reason: EstopReason, active: bool, seq: &mut SeqCounter) -> Frame {
        let m = Estop::new(self.node as u8, reason, active as u8, seq.next()).expect("in range");
        Frame::from_msg(&m)
    }
}

/// `SYSTEM_STATE.mode` values (can-protocol §2).
pub mod mode {
    use super::SystemStateMode;
    pub const IDLE: u8 = 0;
    pub const DOCKED: u8 = 5;
    pub fn name(m: SystemStateMode) -> u8 {
        u8::from(m)
    }
}

/// One node's firmware logic, hardware-free.
pub trait NodeLogic {
    type In;
    type Out: Default;
    const ID: NodeId;

    /// A decoded frame addressed to (or overheard by) this node. [`Core`] has
    /// already processed it.
    fn on_message(&mut self, msg: &Message, now_us: u64, core: &mut Core);

    /// One control step with fresh inputs. Called at the control rate.
    fn step(&mut self, now_us: u64, inputs: &Self::In, core: &mut Core) -> Self::Out;
}

/// Core + logic, the whole node. The runtime (ESP32 main or the sim) only
/// moves frames and IO snapshots in and out of this.
pub struct Runner<L: NodeLogic> {
    pub core: Core,
    pub logic: L,
}

impl<L: NodeLogic> Runner<L> {
    pub fn new(logic: L) -> Self {
        Self { core: Core::new(L::ID), logic }
    }

    /// A frame came in from the bus. Undecodable / unknown frames count as
    /// receive errors only in the driver, not here: they're simply ignored.
    pub fn rx(&mut self, frame: &Frame, now_us: u64) {
        if let Ok(msg) = ricebot_can::decode(frame) {
            self.core.on_message(&msg, now_us);
            self.logic.on_message(&msg, now_us, &mut self.core);
        }
    }

    pub fn step(&mut self, now_us: u64, inputs: &L::In) -> L::Out {
        let out = self.logic.step(now_us, inputs, &mut self.core);
        self.core.tick(now_us);
        out
    }

    /// Next frame to transmit.
    pub fn pop_tx(&mut self) -> Option<Frame> {
        self.core.tx.pop()
    }
}

/// Software timer for periodic transmissions on a fixed grid.
#[derive(Clone, Copy, Debug)]
pub struct Every {
    period_us: u64,
    next_us: u64,
}

impl Every {
    pub const fn new(period_us: u64) -> Self {
        Self { period_us, next_us: 0 }
    }

    /// `true` once per period.
    pub fn due(&mut self, now_us: u64) -> bool {
        if now_us < self.next_us {
            return false;
        }
        self.next_us = if self.next_us == 0 || now_us >= self.next_us + self.period_us {
            now_us + self.period_us
        } else {
            self.next_us + self.period_us
        };
        true
    }

    /// Make the next `due` fire immediately (e.g. on a state change).
    pub fn trigger(&mut self) {
        self.next_us = 0;
    }
}

/// Small numeric helpers that `core` lacks without `libm`.
pub mod num {
    pub fn clamp(v: f32, lo: f32, hi: f32) -> f32 {
        if v < lo {
            lo
        } else if v > hi {
            hi
        } else {
            v
        }
    }

    pub fn abs(v: f32) -> f32 {
        if v < 0.0 { -v } else { v }
    }

    /// Move `cur` toward `target` by at most `max_step`.
    pub fn approach(cur: f32, target: f32, max_step: f32) -> f32 {
        if target > cur + max_step {
            cur + max_step
        } else if target < cur - max_step {
            cur - max_step
        } else {
            target
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use ricebot_can::{SystemState, decode};

    fn sys(armed: bool, seq: u8) -> Message {
        let m = SystemState::new(SystemStateMode::Patrol, armed as u8, false, false, seq).unwrap();
        decode(&Frame::from_msg(&m)).unwrap()
    }

    fn estop() -> Message {
        let m = Estop::new(5, EstopReason::Button, 1, 0).unwrap();
        decode(&Frame::from_msg(&m)).unwrap()
    }

    #[test]
    fn heartbeat_at_10hz_and_boot_info_once() {
        let mut c = Core::new(NodeId::Vacuum);
        let mut hb = 0;
        let mut boot = 0;
        for ms in 0..1000u64 {
            c.tick(ms * 1000);
            while let Some(f) = c.tx.pop() {
                match decode(&f).unwrap() {
                    Message::Heartbeat { node, .. } => {
                        assert_eq!(node, NodeId::Vacuum);
                        hb += 1
                    }
                    Message::BootInfo { .. } => boot += 1,
                    _ => panic!(),
                }
            }
        }
        assert_eq!((hb, boot), (10, 1));
    }

    #[test]
    fn estop_latches_until_armed_goes_0_to_1() {
        let mut c = Core::new(NodeId::Drive);
        c.on_message(&sys(true, 1), 0);
        assert!(c.armed(0));
        c.on_message(&estop(), 10);
        assert!(!c.armed(10));
        c.on_message(&sys(true, 2), 20); // still armed=1: no re-arm
        assert!(!c.armed(20));
        c.on_message(&sys(false, 3), 30);
        c.on_message(&sys(true, 4), 40);
        assert!(c.armed(40));
    }

    #[test]
    fn stale_or_repeated_system_state_is_not_armed() {
        let mut c = Core::new(NodeId::Drive);
        c.on_message(&sys(true, 7), 0);
        assert!(c.armed(SYSTEM_STATE_TIMEOUT_US));
        assert!(!c.armed(SYSTEM_STATE_TIMEOUT_US + 1));
        c.on_message(&sys(true, 7), 400_000); // repeated seq: not fresh
        assert!(!c.armed(400_000));
        c.on_message(&sys(true, 8), 400_000);
        assert!(c.armed(400_000));
    }

    #[test]
    fn tx_queue_drops_oldest_when_full() {
        let mut q: TxQueue<2> = TxQueue::new();
        for id in 1..=3u16 {
            q.push(Frame::new(id, &[]).unwrap());
        }
        assert_eq!(q.dropped, 1);
        assert_eq!(q.pop().unwrap().id, 2);
        assert_eq!(q.pop().unwrap().id, 3);
        assert!(q.pop().is_none());
    }

    #[test]
    fn every_keeps_its_grid() {
        let mut e = Every::new(20_000);
        let fired: u32 = (0..100_000u64).step_by(1000).map(|t| e.due(t) as u32).sum();
        assert_eq!(fired, 5);
    }
}
