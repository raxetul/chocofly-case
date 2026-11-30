[Home](../index.md) › Design › Key parameters
[← Wrist-rest locks](wrist-locks.md) · [↑ Docs home](../index.md) · [Changing the ribs →](changing-ribs.md)

# Key parameters

All parameters are in `scad/chocofly_case.scad`. The tables group them by topic.

## PCB, stack-up and walls

| Parameter | Default | Note |
|---|---|---|
| `tilt` | 8 | degrees, 5–15 |
| `pcb_t` | 1.6 | measure your board |
| `front_clear` | 4.0 | floor→PCB at the front; tallest part is ~2.3 mm (+1 mm for battery room) |
| `wall_t` / `floor_t` | 2.0 / 2.0 | wall (5 lines) and floor (10 layers), PLA |
| `top_round_r` | 1.0 | round on the outer top edge of all walls (stepped, 0.2 mm steps) |

## Clips

See [Clips and dust shields](clips.md).

| Parameter | Default | Note |
|---|---|---|
| `lip_overlap`, `clip_len` | 0.6, 14 | retention vs. insertion force |
| `clip_beam_t` | 1.4 | snap-clip flex beam thickness (inner recess with a 55° ceiling and a 45° root taper) |
| `clip_flat` / `clip_ramp_l` | 3 / 5 | clip head: flat top length, S-curve length each side |
| `clip_tip_ext` | 4.1 | beam extension past the lip on the tip side (= clip_flat/2 + clip_ramp_l − clip_lip_w/2 + 0.1) |
| `lip_round` / `slit_round_r` | 0.5 / 0.3 | round between lip top and snap slope; round on the tip slit edges |

## Dust shields

| Parameter | Default | Note |
|---|---|---|
| `shield_r` / `shield_t` | 1.5 / 0.8 | dust shield behind each clip tip slit: inner radius, thickness |
| `shield_gap` / `shield_top_gap` | 0.5 / 1.85 | shield ends → wall (and → rib legs), more than one 0.4 mm line; shield top → PCB bottom (= `rib_gap` + 0.05, level with the support pads; 0.05 lower so it never shares a face with a pad) |

## Wrist-rest locks

See [Wrist-rest locks](wrist-locks.md).

| Parameter | Default | Note |
|---|---|---|
| `wrist_lock` | [6, 9, 3] | dovetail channel: mouth, back width, depth |
| `wrist_boss_w` / `wrist_back` | 12 / 1.4 | inner housing core width along the edge (+ a curved ramp at each end), housing wall behind the channel |
| `wrist_top_r` | 0.5 | round on the housing top edges |
| `wrist_ramp_max` | 5 | max ramp length at each housing end |
| `wrist_rail_gap` / `wrist_roof` | 2 / 1 | channel top below the PCB bottom (min 1), roof above the channel |
| `wrist_lip_r` / `wrist_lead_in` | 0.5 / 0.4 | round on the mouth lips, entry chamfer at the floor |
| `wrist_bump_r` / `_h` / `_z` | 0.6 / 0.3 / 1.0 | click bump in each channel face: radius, height out of the face, centre height |

## Battery

See [Battery bay](battery.md).

| Parameter | Default | Note |
|---|---|---|
| `battery_pocket` | 1.0 | floor pocket inside the battery rim (1.0 mm floor stays; full floor under the bay posts). The battery is centred on the split, so the y = 52 dovetail is 1.0 mm thick there: glue the halves |
| `battery` | [30, 35, 5] | the SCAD echoes a warning if it hits the MCU pins |

## Bumpers, ribs and feet

See [PCB bumpers](bumpers.md) and [Support ribs](ribs.md).

| Parameter | Default | Note |
|---|---|---|
| `pcb_bumper_d` / `_h` | 7 / 2.0 | bumper size; positions come from `tools/manual_ribs.py` (`BUMPER`), change both together |
| `pcb_bumper_half` | true | half-disc pads; `false` = round pads |
| `center_posts` | true | extra support under the thumbs |
| `rib_drop` | 3.0 | rib top below the pad tops |
| `desk_bumper_d` / `desk_bumper_recess` | 10 / 0.6 | desk foot diameter, seat depth (the seat is 0.5 mm wider) |

## Print

See [Print](../build/print.md).

| Parameter | Default | Note |
|---|---|---|
| `trial_x` | [−142, −22] | plan x range of the `trial_cut` part |

---

[← Wrist-rest locks](wrist-locks.md) · [↑ Docs home](../index.md) · [Changing the ribs →](changing-ribs.md)
