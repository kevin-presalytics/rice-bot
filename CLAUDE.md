# Rice-Bot

Autonomous rice-vacuuming robot. Start with `README.md` and `docs/high-level-design.md`. Decisions are in `docs/decisions/`.

## FreeCAD / CAD work
- CAD is FreeCAD 1.1.3, driven through the FreeCAD MCP server (`tools/freecad-mcp`) or `tools/fc.py`. Delegate modeling to the `cad-modeler` subagent; its conventions are in `.claude/agents/cad-modeler.md`, and the current spec is `cad/design-brief.md`.
- **Before any scripting operation, save a backup** of the `.FCStd` to `cad/backup/` (timestamped) in case the file gets corrupted.
- **Remove backups only after the file is saved and the owner confirms the goal was achieved.** Never delete them earlier.
- Never create or modify documents from `execute_code_async` (off the GUI thread; it crashes FreeCAD). Keep `execute_code` calls short (~90 s limit).
- When unsure of a FreeCAD script, command or API call, check the FreeCAD source at `/home/kevin/projects/house/FreeCAD` rather than guessing.
- Never estimate a dimension: take it from the docs, a datasheet or a vendor model, and mark placeholders as approximate.
- Millimetres everywhere; origin on the floor under the drive-axle midpoint, +X forward, +Y left, +Z up.

## Code
- All source lives in `src/`: shared crates in `src/lib` (no_std, used by several modules), and one module per computer in `src/modules/` — `ros` (Pi), `models` (Jetson), `firmware` (ESP32-C6 nodes). See `src/README.md`.
- Each module has its own Dockerfile with the module folder as build context; `src/lib` comes in as the named context `lib` (`compose.yaml` `additional_contexts`). Keep relative path deps (`../../lib/...`) valid both on the host and in `/workspace/src/...` inside images.
