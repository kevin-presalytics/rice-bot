//! Rice-Bot CAN protocol: identifiers, node IDs and message encode/decode.
//!
//! This crate is the one place both sides of the bus get the protocol from:
//! the Pi (`can_bridge`, tools), the sim plant and all four ESP32-C6 nodes.
//!
//! - [`messages`] is **generated** from `can-network/ricebot.dbc` by
//!   `dbc-codegen` (`generate.sh`). One struct per message with typed, scaled
//!   signal getters/setters, `new(..)` and `TryFrom<&[u8]>`, plus an enum per
//!   `VAL_` table. Do not edit it; change the DBC and re-run the script.
//! - This file is the **hand-written layer** (rust.md §5.2): node IDs, a
//!   driver-independent [`Frame`], [`decode`] into one [`Message`] enum with
//!   the per-node `HEARTBEAT_*` / `BOOT_INFO_*` messages folded into
//!   node-tagged variants, and rolling-counter helpers ([`SeqCounter`],
//!   [`Freshness`]).
//!
//! Conventions (can-protocol.md §1): CAN 2.0B, 11-bit standard IDs,
//! 500 kbit/s, little-endian (Intel) signals, integers on the wire, lower ID =
//! higher priority. Physical scale factors not in the DBC (IMU counts, encoder
//! counts per turn) live in `ricebot-params`.
#![no_std]
#![forbid(unsafe_code)]

/// Generated from `can-network/ricebot.dbc`. See the crate docs.
#[allow(
    clippy::all,
    dead_code,
    unused_imports,
    unused_comparisons,
    unused_variables,
    non_camel_case_types
)]
pub mod messages;

pub use embedded_can;
pub use messages::*;

use embedded_can::{Id, StandardId};

/// Message identifiers (can-protocol.md §2). 11-bit standard IDs.
/// The test `ids_match_dbc` checks these against the generated code.
pub mod id {
    pub const ESTOP: u16 = 0x010;
    pub const SYSTEM_STATE: u16 = 0x020;
    pub const DRIVE_CMD: u16 = 0x100;
    pub const VACUUM_CMD: u16 = 0x110;
    pub const POWER_CMD: u16 = 0x120;
    pub const INDICATOR_CMD: u16 = 0x130;
    pub const WHEEL_ODOM: u16 = 0x200;
    pub const DRIVE_STATUS: u16 = 0x201;
    pub const IMU_GYRO: u16 = 0x210;
    pub const IMU_ACCEL: u16 = 0x211;
    pub const BUMP_CLIFF: u16 = 0x220;
    pub const BATTERY: u16 = 0x300;
    pub const VACUUM_STATUS: u16 = 0x310;
    pub const POWER_STATUS: u16 = 0x320;
    /// `HEARTBEAT` id = `HEARTBEAT_BASE + node id`.
    pub const HEARTBEAT_BASE: u16 = 0x700;
    /// `BOOT_INFO` id = `BOOT_INFO_BASE + node id` (ESP32 nodes only).
    pub const BOOT_INFO_BASE: u16 = 0x780;
}

/// Every device on the bus (can-network/nodes.md).
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
#[repr(u8)]
pub enum NodeId {
    Pi = 0x01,
    Drive = 0x02,
    Sensor = 0x03,
    Vacuum = 0x04,
    Power = 0x05,
}

impl NodeId {
    pub const ALL: [NodeId; 5] = [
        NodeId::Pi,
        NodeId::Drive,
        NodeId::Sensor,
        NodeId::Vacuum,
        NodeId::Power,
    ];

    pub const fn from_u8(v: u8) -> Option<NodeId> {
        match v {
            0x01 => Some(NodeId::Pi),
            0x02 => Some(NodeId::Drive),
            0x03 => Some(NodeId::Sensor),
            0x04 => Some(NodeId::Vacuum),
            0x05 => Some(NodeId::Power),
            _ => None,
        }
    }

    pub const fn name(self) -> &'static str {
        match self {
            NodeId::Pi => "pi",
            NodeId::Drive => "drive",
            NodeId::Sensor => "sensor",
            NodeId::Vacuum => "vacuum",
            NodeId::Power => "power",
        }
    }

    /// Parse a node name (as used in the `NODE` env var of the sim containers).
    pub fn from_name(name: &str) -> Option<NodeId> {
        NodeId::ALL.into_iter().find(|n| n.name() == name)
    }

    pub const fn heartbeat_id(self) -> u16 {
        id::HEARTBEAT_BASE + self as u16
    }

    /// `None` for the Pi, which sends no `BOOT_INFO`.
    pub const fn boot_info_id(self) -> Option<u16> {
        match self {
            NodeId::Pi => None,
            n => Some(id::BOOT_INFO_BASE + n as u16),
        }
    }
}

/// A classic CAN data frame, independent of any driver crate
/// (SocketCAN on Linux, TWAI in esp-hal). Adapters convert to/from this.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Frame {
    pub id: u16,
    pub len: u8,
    pub data: [u8; 8],
}

impl Frame {
    /// Build a frame; `None` if `id` is not 11-bit or `payload` exceeds 8 bytes.
    pub fn new(id: u16, payload: &[u8]) -> Option<Frame> {
        if id > 0x7FF || payload.len() > 8 {
            return None;
        }
        let mut data = [0u8; 8];
        data[..payload.len()].copy_from_slice(payload);
        Some(Frame { id, len: payload.len() as u8, data })
    }

    /// Any generated message as a frame: `Frame::from_msg(&DriveCmd::new(..)?)`.
    pub fn from_msg<M: embedded_can::Frame>(msg: &M) -> Frame {
        let id = match msg.id() {
            Id::Standard(s) => s.as_raw(),
            Id::Extended(_) => unreachable!("ricebot.dbc uses 11-bit IDs only"),
        };
        Frame::new(id, msg.data()).expect("generated messages are ≤ 8 bytes")
    }

    pub fn payload(&self) -> &[u8] {
        &self.data[..self.len as usize]
    }
}

/// Node health reported in every heartbeat.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
#[repr(u8)]
pub enum NodeState {
    Boot = 0,
    Ok = 1,
    Degraded = 2,
    Fault = 3,
    Standby = 4,
}

impl NodeState {
    pub const fn from_u8(v: u8) -> Option<NodeState> {
        match v {
            0 => Some(NodeState::Boot),
            1 => Some(NodeState::Ok),
            2 => Some(NodeState::Degraded),
            3 => Some(NodeState::Fault),
            4 => Some(NodeState::Standby),
            _ => None,
        }
    }
}

/// `HEARTBEAT` (0x700 + node id), 10 Hz from every node.
///
/// The DBC has one `HEARTBEAT_<NODE>` message per node with the same layout;
/// this node-independent struct encodes through `HeartbeatPi`'s generated
/// codec and re-targets the ID (`heartbeat_layouts_identical` checks that).
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Heartbeat {
    pub state: NodeState,
    pub uptime_ms: u32,
    pub tx_err: u8,
    pub rx_err: u8,
    pub seq: u8,
}

impl Heartbeat {
    pub const LEN: usize = HeartbeatPi::MESSAGE_SIZE;

    pub fn encode(&self, node: NodeId) -> Frame {
        let state = HeartbeatPiState::from(self.state as u8);
        let m = HeartbeatPi::new(state, self.uptime_ms, self.tx_err, self.rx_err, self.seq)
            .expect("every field covers its full range");
        Frame::new(node.heartbeat_id(), m.raw()).expect("8-byte payload")
    }

    pub fn decode(payload: &[u8]) -> Result<Heartbeat, DecodeError> {
        let m = HeartbeatPi::try_from(payload).map_err(DecodeError::from)?;
        Ok(Heartbeat {
            state: NodeState::from_u8(u8::from(m.state())).ok_or(DecodeError::BadValue)?,
            uptime_ms: m.uptime_ms(),
            tx_err: m.tx_err(),
            rx_err: m.rx_err(),
            seq: m.seq(),
        })
    }
}

impl From<u8> for HeartbeatPiState {
    fn from(v: u8) -> Self {
        match v {
            0 => HeartbeatPiState::Boot,
            1 => HeartbeatPiState::Ok,
            2 => HeartbeatPiState::Degraded,
            3 => HeartbeatPiState::Fault,
            4 => HeartbeatPiState::Standby,
            x => HeartbeatPiState::_Other(x),
        }
    }
}

/// Why a node last reset (`BOOT_INFO.reset_reason`).
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
#[repr(u8)]
pub enum ResetReason {
    PowerOn = 0,
    Brownout = 1,
    Watchdog = 2,
    Panic = 3,
    Software = 4,
}

impl ResetReason {
    pub const fn from_u8(v: u8) -> Option<ResetReason> {
        match v {
            0 => Some(ResetReason::PowerOn),
            1 => Some(ResetReason::Brownout),
            2 => Some(ResetReason::Watchdog),
            3 => Some(ResetReason::Panic),
            4 => Some(ResetReason::Software),
            _ => None,
        }
    }
}

impl From<u8> for BootInfoDriveResetReason {
    fn from(v: u8) -> Self {
        match v {
            0 => BootInfoDriveResetReason::PowerOn,
            1 => BootInfoDriveResetReason::Brownout,
            2 => BootInfoDriveResetReason::Watchdog,
            3 => BootInfoDriveResetReason::Panic,
            4 => BootInfoDriveResetReason::Software,
            x => BootInfoDriveResetReason::_Other(x),
        }
    }
}

/// `BOOT_INFO` (0x780 + node id), once at boot from each ESP32 node.
/// Encoded through `BootInfoDrive`'s codec (same layout for every node).
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct BootInfo {
    pub fw_major: u8,
    pub fw_minor: u8,
    pub fw_patch: u8,
    /// First 8 hex digits of the git commit.
    pub git_hash: u32,
    pub reset_reason: ResetReason,
}

impl BootInfo {
    /// `None` for the Pi (it sends no `BOOT_INFO`).
    pub fn encode(&self, node: NodeId) -> Option<Frame> {
        let m = BootInfoDrive::new(
            self.fw_major,
            self.fw_minor,
            self.fw_patch,
            self.git_hash,
            BootInfoDriveResetReason::from(self.reset_reason as u8),
        )
        .expect("every field covers its full range");
        Frame::new(node.boot_info_id()?, m.raw())
    }

    pub fn decode(payload: &[u8]) -> Result<BootInfo, DecodeError> {
        let m = BootInfoDrive::try_from(payload).map_err(DecodeError::from)?;
        Ok(BootInfo {
            fw_major: m.fw_major(),
            fw_minor: m.fw_minor(),
            fw_patch: m.fw_patch(),
            git_hash: m.git_hash(),
            reset_reason: ResetReason::from_u8(u8::from(m.reset_reason()))
                .ok_or(DecodeError::BadValue)?,
        })
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum DecodeError {
    /// The ID is valid CAN but not part of the Rice-Bot protocol.
    UnknownId(u16),
    BadLength,
    BadValue,
}

impl From<CanError> for DecodeError {
    fn from(e: CanError) -> Self {
        match e {
            CanError::UnknownMessageId(Id::Standard(s)) => DecodeError::UnknownId(s.as_raw()),
            CanError::UnknownMessageId(Id::Extended(_)) => DecodeError::UnknownId(0xFFFF),
            CanError::InvalidPayloadSize => DecodeError::BadLength,
            _ => DecodeError::BadValue,
        }
    }
}

/// Every message on the bus, decoded. Fixed-ID messages carry the generated
/// struct (read signals with its getters); per-node messages are folded into
/// node-tagged variants.
#[derive(Clone, Copy)]
pub enum Message {
    Estop(Estop),
    SystemState(SystemState),
    DriveCmd(DriveCmd),
    VacuumCmd(VacuumCmd),
    PowerCmd(PowerCmd),
    IndicatorCmd(IndicatorCmd),
    WheelOdom(WheelOdom),
    DriveStatus(DriveStatus),
    ImuGyro(ImuGyro),
    ImuAccel(ImuAccel),
    BumpCliff(BumpCliff),
    Battery(Battery),
    VacuumStatus(VacuumStatus),
    PowerStatus(PowerStatus),
    Heartbeat { node: NodeId, hb: Heartbeat },
    BootInfo { node: NodeId, info: BootInfo },
}

impl Message {
    /// The DBC message name (per-node messages without the node suffix).
    pub fn name(&self) -> &'static str {
        match self {
            Message::Estop(_) => "ESTOP",
            Message::SystemState(_) => "SYSTEM_STATE",
            Message::DriveCmd(_) => "DRIVE_CMD",
            Message::VacuumCmd(_) => "VACUUM_CMD",
            Message::PowerCmd(_) => "POWER_CMD",
            Message::IndicatorCmd(_) => "INDICATOR_CMD",
            Message::WheelOdom(_) => "WHEEL_ODOM",
            Message::DriveStatus(_) => "DRIVE_STATUS",
            Message::ImuGyro(_) => "IMU_GYRO",
            Message::ImuAccel(_) => "IMU_ACCEL",
            Message::BumpCliff(_) => "BUMP_CLIFF",
            Message::Battery(_) => "BATTERY",
            Message::VacuumStatus(_) => "VACUUM_STATUS",
            Message::PowerStatus(_) => "POWER_STATUS",
            Message::Heartbeat { .. } => "HEARTBEAT",
            Message::BootInfo { .. } => "BOOT_INFO",
        }
    }

    /// Encode back to a frame.
    pub fn to_frame(&self) -> Frame {
        match self {
            Message::Estop(m) => Frame::from_msg(m),
            Message::SystemState(m) => Frame::from_msg(m),
            Message::DriveCmd(m) => Frame::from_msg(m),
            Message::VacuumCmd(m) => Frame::from_msg(m),
            Message::PowerCmd(m) => Frame::from_msg(m),
            Message::IndicatorCmd(m) => Frame::from_msg(m),
            Message::WheelOdom(m) => Frame::from_msg(m),
            Message::DriveStatus(m) => Frame::from_msg(m),
            Message::ImuGyro(m) => Frame::from_msg(m),
            Message::ImuAccel(m) => Frame::from_msg(m),
            Message::BumpCliff(m) => Frame::from_msg(m),
            Message::Battery(m) => Frame::from_msg(m),
            Message::VacuumStatus(m) => Frame::from_msg(m),
            Message::PowerStatus(m) => Frame::from_msg(m),
            Message::Heartbeat { node, hb } => hb.encode(*node),
            Message::BootInfo { node, info } => {
                info.encode(*node).expect("decoded BOOT_INFO always has an ESP32 node")
            }
        }
    }
}

/// Two messages are equal when they encode to the same frame.
impl PartialEq for Message {
    fn eq(&self, other: &Self) -> bool {
        self.to_frame() == other.to_frame()
    }
}

impl core::fmt::Debug for Message {
    fn fmt(&self, f: &mut core::fmt::Formatter<'_>) -> core::fmt::Result {
        match self {
            Message::Heartbeat { node, hb } => write!(f, "HEARTBEAT {{ node: {node:?}, {hb:?} }}"),
            Message::BootInfo { node, info } => write!(f, "BOOT_INFO {{ node: {node:?}, {info:?} }}"),
            m => {
                let fr = m.to_frame();
                write!(f, "{} {:#05x} {:02x?}", m.name(), fr.id, fr.payload())
            }
        }
    }
}

/// Decode any frame on the bus.
pub fn decode(frame: &Frame) -> Result<Message, DecodeError> {
    let sid = StandardId::new(frame.id).ok_or(DecodeError::UnknownId(frame.id))?;
    let node_of = |base: u16| NodeId::from_u8((frame.id - base) as u8).ok_or(DecodeError::UnknownId(frame.id));
    let payload = frame.payload();
    use Messages as G;
    Ok(match Messages::from_can_message(Id::Standard(sid), payload)? {
        G::Estop(m) => Message::Estop(m),
        G::SystemState(m) => Message::SystemState(m),
        G::DriveCmd(m) => Message::DriveCmd(m),
        G::VacuumCmd(m) => Message::VacuumCmd(m),
        G::PowerCmd(m) => Message::PowerCmd(m),
        G::IndicatorCmd(m) => Message::IndicatorCmd(m),
        G::WheelOdom(m) => Message::WheelOdom(m),
        G::DriveStatus(m) => Message::DriveStatus(m),
        G::ImuGyro(m) => Message::ImuGyro(m),
        G::ImuAccel(m) => Message::ImuAccel(m),
        G::BumpCliff(m) => Message::BumpCliff(m),
        G::Battery(m) => Message::Battery(m),
        G::VacuumStatus(m) => Message::VacuumStatus(m),
        G::PowerStatus(m) => Message::PowerStatus(m),
        G::HeartbeatPi(_)
        | G::HeartbeatDrive(_)
        | G::HeartbeatSensor(_)
        | G::HeartbeatVacuum(_)
        | G::HeartbeatPower(_) => {
            Message::Heartbeat { node: node_of(id::HEARTBEAT_BASE)?, hb: Heartbeat::decode(payload)? }
        }
        G::BootInfoDrive(_) | G::BootInfoSensor(_) | G::BootInfoVacuum(_) | G::BootInfoPower(_) => {
            Message::BootInfo { node: node_of(id::BOOT_INFO_BASE)?, info: BootInfo::decode(payload)? }
        }
    })
}

/// Sender side of the `seq` rolling counter: +1 (wrapping) every frame.
#[derive(Clone, Copy, Debug, Default)]
pub struct SeqCounter(u8);

impl SeqCounter {
    pub const fn new() -> Self {
        SeqCounter(0)
    }

    /// The value for the next frame.
    pub fn next(&mut self) -> u8 {
        let v = self.0;
        self.0 = self.0.wrapping_add(1);
        v
    }
}

/// Receiver side of `seq`: a repeated value is **not fresh** (can-protocol §1),
/// so a stuck sender re-transmitting one buffer can't keep a watchdog alive.
#[derive(Clone, Copy, Debug, Default)]
pub struct Freshness {
    last: Option<u8>,
}

impl Freshness {
    pub const fn new() -> Self {
        Freshness { last: None }
    }

    /// `true` if `seq` differs from the previous frame's. Always records it.
    pub fn accept(&mut self, seq: u8) -> bool {
        let fresh = self.last != Some(seq);
        self.last = Some(seq);
        fresh
    }

    /// Forget the last value (e.g. after the sender rebooted or timed out).
    pub fn reset(&mut self) {
        self.last = None;
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    const HB: Heartbeat = Heartbeat {
        state: NodeState::Ok,
        uptime_ms: 0x0102_0304,
        tx_err: 7,
        rx_err: 9,
        seq: 200,
    };

    #[test]
    fn heartbeat_round_trip_every_node() {
        for node in NodeId::ALL {
            let frame = HB.encode(node);
            assert_eq!(decode(&frame), Ok(Message::Heartbeat { node, hb: HB }));
        }
    }

    #[test]
    fn heartbeat_golden_bytes() {
        let f = HB.encode(NodeId::Drive);
        assert_eq!(f.id, 0x702);
        assert_eq!(f.payload(), &[1, 0x04, 0x03, 0x02, 0x01, 7, 9, 200]);
    }

    #[test]
    fn heartbeat_layouts_identical() {
        let pi = HeartbeatPi::new(HeartbeatPiState::Degraded, 0xDEADBEEF, 1, 2, 3).unwrap();
        let drive = HeartbeatDrive::new(HeartbeatDriveState::Degraded, 0xDEADBEEF, 1, 2, 3).unwrap();
        let sensor = HeartbeatSensor::new(HeartbeatSensorState::Degraded, 0xDEADBEEF, 1, 2, 3).unwrap();
        let vacuum = HeartbeatVacuum::new(HeartbeatVacuumState::Degraded, 0xDEADBEEF, 1, 2, 3).unwrap();
        let power = HeartbeatPower::new(HeartbeatPowerState::Degraded, 0xDEADBEEF, 1, 2, 3).unwrap();
        for raw in [drive.raw(), sensor.raw(), vacuum.raw(), power.raw()] {
            assert_eq!(raw, pi.raw());
        }
    }

    #[test]
    fn boot_info_round_trip_and_layouts() {
        let info = BootInfo { fw_major: 1, fw_minor: 2, fw_patch: 3, git_hash: 0xA1B2C3D4, reset_reason: ResetReason::Watchdog };
        for node in [NodeId::Drive, NodeId::Sensor, NodeId::Vacuum, NodeId::Power] {
            let f = info.encode(node).unwrap();
            assert_eq!(f.id, 0x780 + node as u16);
            assert_eq!(decode(&f), Ok(Message::BootInfo { node, info }));
        }
        assert!(info.encode(NodeId::Pi).is_none());
        let r = BootInfoDriveResetReason::Watchdog;
        let raws = [
            *BootInfoDrive::new(1, 2, 3, 0xA1B2C3D4, r).unwrap().raw(),
            *BootInfoSensor::new(1, 2, 3, 0xA1B2C3D4, BootInfoSensorResetReason::Watchdog).unwrap().raw(),
            *BootInfoVacuum::new(1, 2, 3, 0xA1B2C3D4, BootInfoVacuumResetReason::Watchdog).unwrap().raw(),
            *BootInfoPower::new(1, 2, 3, 0xA1B2C3D4, BootInfoPowerResetReason::Watchdog).unwrap().raw(),
        ];
        assert!(raws.iter().all(|r| r == &raws[0]));
        assert_eq!(raws[0], [1, 2, 3, 0xD4, 0xC3, 0xB2, 0xA1, 2]);
    }

    #[test]
    fn rejects_bad_frames() {
        let short = Frame::new(0x702, &[1, 2, 3]).unwrap();
        assert_eq!(decode(&short), Err(DecodeError::BadLength));
        let bad_state = Frame::new(0x702, &[99, 0, 0, 0, 0, 0, 0, 0]).unwrap();
        assert_eq!(decode(&bad_state), Err(DecodeError::BadValue));
        let unknown_node = Frame::new(0x7F0, &[1, 0, 0, 0, 0, 0, 0, 0]).unwrap();
        assert_eq!(decode(&unknown_node), Err(DecodeError::UnknownId(0x7F0)));
        let pi_boot_info = Frame::new(0x781, &[0; 8]).unwrap();
        assert_eq!(decode(&pi_boot_info), Err(DecodeError::UnknownId(0x781)));
        let short_cmd = Frame::new(id::DRIVE_CMD, &[0; 4]).unwrap();
        assert_eq!(decode(&short_cmd), Err(DecodeError::BadLength));
        assert!(Frame::new(0x800, &[]).is_none());
        assert!(Frame::new(0x100, &[0; 9]).is_none());
    }

    #[test]
    fn node_names_round_trip() {
        for node in NodeId::ALL {
            assert_eq!(NodeId::from_name(node.name()), Some(node));
        }
    }

    #[test]
    fn ids_match_dbc() {
        fn raw(i: Id) -> u16 {
            match i {
                Id::Standard(s) => s.as_raw(),
                Id::Extended(_) => panic!("extended id"),
            }
        }
        let pairs = [
            (id::ESTOP, Estop::MESSAGE_ID),
            (id::SYSTEM_STATE, SystemState::MESSAGE_ID),
            (id::DRIVE_CMD, DriveCmd::MESSAGE_ID),
            (id::VACUUM_CMD, VacuumCmd::MESSAGE_ID),
            (id::POWER_CMD, PowerCmd::MESSAGE_ID),
            (id::INDICATOR_CMD, IndicatorCmd::MESSAGE_ID),
            (id::WHEEL_ODOM, WheelOdom::MESSAGE_ID),
            (id::DRIVE_STATUS, DriveStatus::MESSAGE_ID),
            (id::IMU_GYRO, ImuGyro::MESSAGE_ID),
            (id::IMU_ACCEL, ImuAccel::MESSAGE_ID),
            (id::BUMP_CLIFF, BumpCliff::MESSAGE_ID),
            (id::BATTERY, Battery::MESSAGE_ID),
            (id::VACUUM_STATUS, VacuumStatus::MESSAGE_ID),
            (id::POWER_STATUS, PowerStatus::MESSAGE_ID),
            (NodeId::Pi.heartbeat_id(), HeartbeatPi::MESSAGE_ID),
            (NodeId::Drive.heartbeat_id(), HeartbeatDrive::MESSAGE_ID),
            (NodeId::Sensor.heartbeat_id(), HeartbeatSensor::MESSAGE_ID),
            (NodeId::Vacuum.heartbeat_id(), HeartbeatVacuum::MESSAGE_ID),
            (NodeId::Power.heartbeat_id(), HeartbeatPower::MESSAGE_ID),
            (NodeId::Drive.boot_info_id().unwrap(), BootInfoDrive::MESSAGE_ID),
            (NodeId::Sensor.boot_info_id().unwrap(), BootInfoSensor::MESSAGE_ID),
            (NodeId::Vacuum.boot_info_id().unwrap(), BootInfoVacuum::MESSAGE_ID),
            (NodeId::Power.boot_info_id().unwrap(), BootInfoPower::MESSAGE_ID),
        ];
        for (hand, generated) in pairs {
            assert_eq!(hand, raw(generated));
        }
    }

    #[test]
    fn seq_counter_wraps_and_freshness_rejects_repeats() {
        let mut c = SeqCounter::new();
        let mut f = Freshness::new();
        for i in 0..300u32 {
            let s = c.next();
            assert_eq!(s, (i % 256) as u8);
            assert!(f.accept(s));
        }
        assert!(!f.accept(43));
        assert!(f.accept(44) && !f.accept(44));
        f.reset();
        assert!(f.accept(44));
    }

    #[test]
    fn typed_signals_scale_and_round_trip() {
        // 25 mA/LSB currents, bool flags, signed speeds.
        let m = DriveStatus::new(-5, 300, 1000, 25, false, true, false, false, true, false, false, true, 7).unwrap();
        assert_eq!(m.cur_l_raw_val(), 40);
        let Message::DriveStatus(d) = decode(&Frame::from_msg(&m)).unwrap() else { panic!() };
        assert_eq!((d.meas_l_mm_s(), d.meas_r_mm_s(), d.cur_l(), d.cur_r()), (-5, 300, 1000, 25));
        assert!(d.driver_r_fault() && d.cmd_timeout() && d.not_armed() && !d.stall_l());
        // Out-of-range values are refused.
        assert!(VacuumCmd::new(VacuumCmdRun::On, 101, 0, 0).is_err());
        assert!(DriveCmd::new(1001, 0, false, 0).is_err());
    }
}
