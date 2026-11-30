[Home](../index.md) › Design › Design summary
[← Assembly](../build/assembly.md) · [↑ Docs home](../index.md) · [Clips and dust shields →](clips.md)

# Design summary

This table gives a short overview of the case. Each long item has its own page.

| Item | Implementation |
|---|---|
| Tilt | `tilt` 5–15° (SCAD default 8°; 5° and 8° are built), back raised; flat base, walls vertical, PCB plane tilted |
| Height | Front tip 7.6 mm total (2.0 floor + 4.0 clearance + 1.6 PCB); back 19.2 mm at 5°, 26.2 mm at 8° |
| Edges | Wall around the whole outline, flush with the PCB top face (≥ 90 % of the edge covered; USB/switch reliefs only) |
| Hug points | 12 snap clips in the wall, each with a dust shield behind its tip slit → [Clips and dust shields](clips.md) |
| Stiffening spines | 2 left-right spines per half at rib height → [Stiffening spines](spines.md) |
| Support lines | 3 ribs per half, parallel to key columns 1, 3 and 5 → [Support ribs](ribs.md) |
| PCB bumpers | Half Ø7 × 2 mm bumpers beside the diodes, plus 3 full posts → [PCB bumpers](bumpers.md) |
| Battery | Bay under the nice!nano, top centre, with a floor pocket → [Battery bay](battery.md) |
| Desk feet | 10 recessed seats Ø10.5 × 0.6 mm |
| Split | Left/right at x = 0, 3 dovetails + raised seam strip; each half ≈ 159 × 137 mm. PLA solid (STL volume × 1.24 g/cm³; the slicer gives the exact value): 62.9 / 61.8 g at 5°, 72.7 / 71.4 g at 8° |
| Openings | USB plug relief in the notch wall (2 mm), power-switch finger relief (1 mm) |
| Wrist-rest locks | 2 dovetail channels per half in the slanted front wall → [Wrist-rest locks](wrist-locks.md) |

The SCAD parameters are in [Key parameters](parameters.md).

---

[← Assembly](../build/assembly.md) · [↑ Docs home](../index.md) · [Clips and dust shields →](clips.md)
