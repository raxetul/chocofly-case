[Home](../index.md) › Design › Support ribs
[← Stiffening spines](spines.md) · [↑ Docs home](../index.md) · [PCB bumpers →](bumpers.md)

# Support ribs

Each half has 3 support lines (ribs). They carry the [PCB bumpers](bumpers.md).

- The ribs sit under key columns 1, 3 and 5 (counted from the outer edge), each **parallel to its key column**.
- The ribs follow the diodes, so the right ribs are not exact x-mirrors of the left ones (the board uses the same switch footprint on both halves).
- The rib top is 4.8 mm under the PCB (`rib_drop` = 3 mm below the pad tops), so it clears every part without notches. The pads keep their height.

## Rib legs

The back ends of L:1, L:2, L:3, R:1 and R:2 stop short of a top snap clip's flex beam. Each of these ribs has a **leg to the back wall**:

- a diagonal 3 mm inside the PCB edge, then straight into the wall;
- ≥ 1.5 mm past the beam's slits, so the clips still flex.

| Rib leg | L:1 | L:2 | L:3 | R:1 | R:2 |
|---|---|---|---|---|---|
| Sideways distance (mm) | 10.6 | 11.2 | 4.5 | 1.4 | 2.2 |

To move a rib, see [Changing the ribs](changing-ribs.md).

---

[← Stiffening spines](spines.md) · [↑ Docs home](../index.md) · [PCB bumpers →](bumpers.md)
