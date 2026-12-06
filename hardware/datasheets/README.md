# Datasheets

| File | Part | Source |
|---|---|---|
| `jgb37-520-12v178-table.png` | JGB37-520 gearmotor spec table (all ratios, 6 V and 12 V). Rice-Bot uses the **12 V / 56:1 / 178 RPM** row. | Screenshot, 2026-12-02, of the Abra Electronics product page: https://abra-electronics.com/electromechanical/motors/gear-motors/metal-gearmotors/jgb37-520-series/jgb37-520-6v45-e-6v-45rpm-jgb37-520-high-torque-class-geared-motor-with-encoderand-wires.html. The last column's sub-header says "Torque (KG.cm)" but is the gearbox length in mm. The "at load" current (0.45 A in every row) doesn't fit the no-load/stall figures; see `robot.yaml` `motor:`. |
