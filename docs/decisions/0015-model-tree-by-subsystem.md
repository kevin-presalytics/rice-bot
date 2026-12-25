# 0015. CAD model tree by subsystem, part source as a property

Status: **Accepted** (2026-12-25), option B. The owner asked for this follow-up in the TODO of PR #14 ("make the model hierarchy match the subsystems") and signed off the ADR on 2026-12-25.

## Context

`rice-bot-carriers.FCStd` has two kinds of top-level groups: `Envelopes/` (stand-ins for bought parts) and `Printed/` (the designed parts). The six `Subassemblies/Sub_*` containers added in PR #14 hold only `App::Link`s to those parts, and they are hidden. Consequences:

- Toggling a subsystem in the GUI does nothing useful: its links are hidden and the originals stay visible.
- One subsystem's parts are spread over two groups; a designer has to cross the printed / bought split to find them.
- "Printed or bought" is metadata about where a part comes from. It should not decide where the part sits in the tree.

About 30 scripts in `cad/alt-carriers/scripts/` (and several shared ones in `cad/scripts/`) walk `Printed` or `Envelopes` by name.

## Decision (proposed)

1. **Every solid carries three properties:** `Source` (printed / bought / hardware / assumed-envelope), `Subsystem` (CHS / DRV / VAC / PWR / ELE / SEN) and `Verified` (false while the size is ASSUMED). Scripts select parts with a helper `parts(source=None, subsystem=None)` instead of walking group names.
2. **The real parts live inside their `Sub_*` container** (option B). The containers keep identity placement, so no position, shape, export, BOM or check result changes. The links are removed.
3. `Envelopes/` and `Printed/` are deleted when empty, or kept only as non-geometry folders if a script still needs them.
4. Shared items that `subassemblies.json` splits by quantity (screw kits, perfboard parts, connectors) keep one part in the primary subsystem; the split is listed in the BOM only.

Step 1 is safe under either option and is done first. Steps 2 to 4 are what needs the owner's confirmation.

## Options considered

| Option | Verdict |
|---|---|
| A. Properties only; keep `Envelopes/` + `Printed/`; the `Sub_*` containers stay link-only | Smallest change, no script rewrite. Does not fix show/hide in the GUI or the split tree, which was the complaint |
| **B. Properties, plus move the real parts into `Sub_*` (proposed)** | Show/hide works, one subsystem is one place in the tree. Needs the helper and a script-by-script switch, each checked against the pre-change output |
| C. Rebuild as a proper multi-file assembly (one document per subsystem) | Cleanest for drawing packages, but links across documents are fragile in FreeCAD, and every script assumes one document |

## Risks

- A script that still walks `Printed` by name silently finds nothing after the move. Mitigation: switch every script to the helper first, and compare each against the pre-change output (BOM, STL set, interference pairs, mass 3189 g, CoM, bed fit of 47 parts).
- Moving a part under an `App::Part` changes its placement frame if the container is not identity, and dependency order matters for features and sketches. Mitigation: containers keep identity placement; check `InList` / `OutList` before each move; recompute and compare shapes.
- Binary `.FCStd`: only one worktree may change it; backups are taken before every scripted change.

## Consequences if accepted

- The model tree is the six subsystems; `Space` on a container shows or hides exactly that subsystem.
- Scripts filter by property, so new queries ("every bought part in Power that is not verified") are one line.
- `cad/alt-carriers/README.md`, `packages/README.md` and the script docstrings describe the new tree.
