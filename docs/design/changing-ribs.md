[Home](../index.md) › Design › Changing the ribs
[← Key parameters](parameters.md) · [↑ Docs home](../index.md) · [Assumptions →](assumptions.md)

# Changing the ribs

Edit `data/rib_layout.json` (left half, PCB mm; the right half is derived):

| Key | What |
|---|---|
| `ribs` | Each rib: `column` (key column from the outer edge), `front` and `back` end. The right rib uses the same column on the right half |
| `diode_gap` | Straight edge of a rib bumper or riser to its diode envelope (mm), 1.5 |
| `front_shift` | Rib bumper position to the front of the diode centre, along the column (mm), 0.9 |
| `skip_keys` | Per rib: keys without a bumper, 1 = front key (column 5: `[1]`) |
| `slot_overlap_max` | Largest part of a bumper that may lie over a PCB slot (fraction) |
| `risers` | Marks for half bumpers without a rib: placed beside the nearest key's diode (left half), parallel to its column; the right riser is the exact mirror |
| `full_posts` | Full Ø7 bumpers; mirrored pair, or one split post when x = 0 |
| `side_pads` | Half bumpers at an exact position (checked, not moved): under the PCB side notches |
| `spines` | `{name, y, inner_x?}`: left-right stiffening spine at PCB y, from the outer wall to `inner_x` (free end) or the next wall; ends pulled back from clip beams and wrist locks; mirrored |
| `edge_pads` | `[x, y, angle]` at an exact position (checked, not moved): half bumpers at the snap clips, straight edge along the PCB edge, kept clear of the clip beams |
| `wrist_locks` | `fractions` of each half's slanted front edge (from the centre end), `boss_w`; mirrored, must not touch a clip |

## What `make ribs` does

`make ribs` puts one half bumper beside the diode of each key in the column. The straight edge is
`diode_gap` from the diode for every key, so the bumpers line up, and the round side points away from
the diode. Each bumper moves `front_shift` to the front, or as far as the socket in front allows. The
socket is the real Z-shaped body from the footprint, not a box. The whole half disc stays ≥ 0.5 mm from
parts, solder surfaces and peg holes. The rib runs through the bumpers, parallel to the column,
`rib_drop` below the pad tops. A rib end that stops short of a snap clip gets a leg to the wall past the
clip beam. Risers, full posts and wrist locks must be empty on **both** halves, so they stay exact
mirrors. The battery bay rim joins the front posts and the central risers. Then run `make stl test`, and
`make showcase blend` for the Blender files ([Regenerate](../develop/regenerate.md)).

```
 one key, seen from the bottom            ║ = diode, |D) = rib bumper
        ┌───────────────┐
        │    socket     │
        └───────────────┘
            ║              straight edge 1.5 mm from the diode envelope,
            ║   |D)        round side away from the diode,
                |D)        0.9 mm to the front of the diode centre
        ┌──────┐
        │socket└────────┐
        └───────────────┘
```

---

[← Key parameters](parameters.md) · [↑ Docs home](../index.md) · [Assumptions →](assumptions.md)
