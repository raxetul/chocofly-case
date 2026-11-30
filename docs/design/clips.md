[Home](../index.md) › Design › Clips and dust shields
[← Design summary](summary.md) · [↑ Docs home](../index.md) · [Stiffening spines →](spines.md)

# Clips and dust shields

The case holds the PCB with 12 snap clips (the hug points). A dust shield stands behind each clip tip slit.

## Clip positions

| Edge | Clips | Position |
|---|---|---|
| Front edge | 4 (2/side) | at 36 % and 64 % of the slanted edge |
| Top edge | 6 (3/side) | |
| Outer side edges | 2 (1/side) | mid-edge |

## Flex beam

- Each clip is a horizontal flex beam in the wall, recessed on the inner side to 1.4 mm (the wall is 2.0 mm).
- The strain is 1.43 % (PLA limit ≈ 1.5 %, estimate — VERIFY against the filament TDS).
- The lip is 0.6 mm, ≥ 2.9 mm from keycaps.

## Clip head

- Each clip head is part of the wall top: 3 mm flat in the middle (1.3 mm above the wall top), then a 5 mm S-curve down to the wall top on both sides.
- The head has the same r 1 mm outer round as the wall, so it merges into the wall with no seam.
- The lip over the PCB tapers with a round at both ends.
- The lip has an r 0.5 mm round between its top and the snap slope.

## Tip slit

- The beam is 4.1 mm longer on the tip side, so the tip slit sits where the wall top is plain again.
- The slit's top and outer edges have an r 0.3 mm round.
- The lip-to-root distance is unchanged (same bending strain).

## Dust shield

- Behind each tip slit a free-standing **dust shield** (half ring, inner r 1.5 mm, 0.8 mm thick, open side toward the slit) stands on the floor.
- The shield is 0.5 mm from the wall.
- Its top is level with the support pad tops (1.8 mm under the PCB, no bumper).
- At L:top_flat and L:top_slant:0.22 it is trimmed 0.5 mm short of the rib leg.

Parameters: [Clips](parameters.md#clips) and [Dust shields](parameters.md#dust-shields).

---

[← Design summary](summary.md) · [↑ Docs home](../index.md) · [Stiffening spines →](spines.md)
