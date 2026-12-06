//! The committed src/messages.rs must come from the current
//! can-network/ricebot.dbc. Runs from the repo checkout; inside a module's
//! Docker build only src/lib exists, so the DBC is missing and the test skips.

/// POSIX `cksum` (CRC-32/CKSUM), the same value generate.sh records.
fn cksum(data: &[u8]) -> u32 {
    fn update(mut crc: u32, b: u8) -> u32 {
        crc ^= (b as u32) << 24;
        for _ in 0..8 {
            crc = if crc & 0x8000_0000 != 0 { (crc << 1) ^ 0x04C1_1DB7 } else { crc << 1 };
        }
        crc
    }
    let mut crc = data.iter().fold(0u32, |c, &b| update(c, b));
    let mut len = data.len();
    while len > 0 {
        crc = update(crc, len as u8);
        len >>= 8;
    }
    !crc
}

#[test]
fn generated_code_matches_dbc() {
    let dir = std::path::Path::new(env!("CARGO_MANIFEST_DIR"));
    let dbc_path = dir.join("../../../can-network/ricebot.dbc");
    let Ok(dbc) = std::fs::read(&dbc_path) else {
        eprintln!("skip: {} not found (Docker build context)", dbc_path.display());
        return;
    };
    let generated = std::fs::read_to_string(dir.join("src/messages.rs")).unwrap();
    let recorded: u32 = generated
        .lines()
        .find_map(|l| l.strip_prefix("// DBC cksum: "))
        .expect("header line missing; re-run generate.sh")
        .trim()
        .parse()
        .unwrap();
    assert_eq!(cksum(&dbc), recorded, "ricebot.dbc changed: run src/lib/ricebot-can/generate.sh");
}
