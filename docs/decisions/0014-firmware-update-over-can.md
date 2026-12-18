# 0014. Firmware update over CAN (UDS)

Status: **Proposed** (2026-12-17). The owner decided the direction (flash the nodes over CAN with UDS); the details below are a proposal and are not Accepted until the owner confirms them and the *verify* items are checked.

## Context

The perfboard carriers ([ADR 0013](0013-connectors-and-joints.md), branch `connectors`) put the DevKits on sockets inside the stacked body, so their USB ports are not reachable. The nodes already share a CAN bus, `can_bridge` runs on the Pi, and `BOOT_INFO` reports each node's firmware version.

## Decision (proposed)

1. **Routine updates go over CAN with UDS (ISO 14229) on ISO-TP (ISO 15765-2)**, classic CAN, from the Pi, one node at a time.
2. **Two app slots per node, updates written to the inactive slot, rollback if the new image does not confirm** (it confirms only after it has sent `BOOT_INFO` and heard three Pi heartbeats).
3. **First flash and recovery are by USB on the bench**, with the DevKit lifted out of its sockets. Neither the bootloader nor the partition table is updated over CAN.
4. The UDS server lives inside the normal node firmware (no separate CAN bootloader for now).
5. A host tool `ricebot-flash` in `ricebot-tools`; the firmware sims get the same server so the procedure is tested on `vcan0` first.
6. IDs: request `0x640 + node_id`, response `0x650 + node_id`, added to the DBC.

The full procedure, the services, the preconditions and the risks are in [`docs/flashing-over-can.md`](../flashing-over-can.md).

## Options considered

| Option | Verdict |
|---|---|
| **A. UDS server in the app + two OTA slots + rollback (proposed)** | Standard bootloader validates images; no custom bootloader. Cannot update a node whose app no longer talks CAN (needs the bench) |
| B. Custom small CAN bootloader in a factory partition | Recovers a bad app without the bench. More code, a second CAN stack to maintain, a bigger firmware project |
| C. Keep USB access to every DevKit | Needs board-edge DevKits and cable reach in the CAD; works with no firmware, but a cable has to be run to each node for each update |
| D. Update over Wi-Fi (the power node has it) | Only the power node has a radio; the others would need it forwarded over CAN anyway |

## Risks and open items (all to verify)

- Rollback needs a bootloader with app rollback enabled; the prebuilt one may not have it.
- What the Rust OTA API supports in the pinned `esp-hal` version.
- A `no_std` ISO-TP crate or our own segmenter.
- SuperMini flash size; release image sizes against the slot size.
- Transfer time on a shared bus (arithmetic gives 25-30 s of bus time for 600 kB; the real figure is unmeasured).
- The security level (a fixed key to prevent accidents, not to resist an attacker).

## Consequences if accepted

- `can-network/ricebot.dbc` gets the request and response messages; `can-protocol.md` gets a section.
- `firmware-requirements.md` gets requirements for the UDS server, the confirm rule and the partition layout.
- `ricebot-tools` gets `ricebot-flash`; `node-common` gets the server (real and sim).
- The CAD needs lift-out clearance for each DevKit, not USB reach.
