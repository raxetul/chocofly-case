[Home](../index.md) › Design › PCB bumpers
[← Support ribs](ribs.md) · [↑ Docs home](../index.md) · [Battery bay →](battery.md)

# PCB bumpers

The PCB sits on silicone bumpers, not on hard plastic. The bumper parts are in [Materials](../build/materials.md).

## Count

| Bumper | Per half | Shape |
|---|---|---|
| Rib bumpers | 11 | half of a Ø7 × 2 mm bumper |
| Risers | 2 | half |
| Side-notch pad | 1 | half |
| Edge pads | 4 | half |
| Full posts | 3 for the whole board | **full Ø7 posts** |

## Rib bumpers

- There is one rib bumper per key, beside its THT diode.
- The straight edge is parallel to the column, 1.5 mm from the diode envelope (≈ 1.8 mm from the glass body).
- The round side points away from the diode, so each reads as a **"D" seen from the bottom on both halves**.
- Along the column each bumper sits 0.9 mm to the front of the diode centre, beside the Z-shaped hot-swap socket.
- The front key of column 5 (L:3, R:3) has no bumper.

## Risers

- The risers sit at (±31.0, 73.4) and (±37.8, 45.1), with no rib.
- The straight edge is parallel to the nearest key column, 1.5 mm from the left diodes. The round side points away.
- The right risers are exact mirrors.

## Full posts

- The full posts sit at (±26.55, 31.7), on the unpopulated encoder areas, and at (0, 4.6) on the centre line.
- Each case half prints half of the centre pad.

## Edge and side-notch pads

- The straight edge runs along the PCB edge. The round side points inward.

## Rules for all bumpers

- 0.2 mm preload.
- Every bumper sits on empty PCB: ≥ 0.5 mm from parts, solder surfaces and peg holes.
- 🟡 The top-row rib bumpers bridge a PCB slot (≤ 25 % of the bumper area); there is no slot-free spot beside those diodes.

Parameters: [Bumpers, ribs and feet](parameters.md#bumpers-ribs-and-feet). Layout: [Changing the ribs](changing-ribs.md).

---

[← Support ribs](ribs.md) · [↑ Docs home](../index.md) · [Battery bay →](battery.md)
