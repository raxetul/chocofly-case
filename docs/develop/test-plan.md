[Home](../index.md) › Develop › Test plan
[← Agentic workflow](agentic-workflow.md) · [↑ Docs home](../index.md) · [Contributing →](../../CONTRIBUTING.md)

# Test plan — Chocofly case v3.0

Scope: the parametric model (`scad/chocofly_case.scad`), its generated data, and the exported print parts.
Automated tests run against the STL set of one tilt (`CHOCOFLY_TILT`); `make test` runs all exported tilts.

## How to run

```sh
tools/fetch_chocofly.sh                      # KiCad board + gerbers (needed by UT-03..05)
export CHOCOFLY_PCB=vendor/chocofly/pcb/chocofly.kicad_pcb
export CHOCOFLY_GERBER=vendor/chocofly/pcb/chocofly_v3_0_pcb.zip
make stl test                                # TILTS="5 8"; or: CHOCOFLY_TILT=8 pytest -q tests (reads stl/8deg/)
```

Tests needing an absent input are **skipped**, never passed. Booleans use the manifold engine (exact volumes).

## Results (this delivery)

| Tilt | Unit | Integration | Total |
|---|---|---|---|
| 5° (exported) | 33/33 (KiCad source in `vendor/`) | 27/27 (IT-15 skipped without the trial cut) | 60 passed |
| 8° (exported) | 33/33 | 27/27 (IT-15 skipped without the trial cut) | 60 passed (`CHOCOFLY_TILT=8`) |

Other tilts are not exported with the current rib layout; their tests skip until `make stl TILTS=10` (files in `stl/10deg/`).

## Unit tests — `tests/test_unit_design.py`, `tests/test_unit_parts.py`

| ID | Test | Method | Pass criteria |
|---|---|---|---|
| UT-01 | Arc sampling | 3-point arc → polyline | Passes start/mid/end, constant radius |
| UT-02 | Footprint transform | local → board → local | Round-trip < 1e-9 mm |
| UT-03 | Board outline | Chain Edge.Cuts | 304.00 × 133.50 mm (± 0.05) = published size |
| UT-04 | Transform vs. fab data | All plated pads vs. `PTH.drl` | > 400 holes, max error < 0.01 mm |
| UT-05 | Part inventory | Footprint count | 60 switches, 62 diodes, ENC1/ENC2, ProMicro |
| UT-06 | Support lines count | Data | 3 ribs per half, same on both halves |
| UT-07 | Rib run | Geometry | Front → back, on the board; > 65 mm unless marked `short` in `data/rib_layout.json` |
| UT-08 | Rib notch profile | Intervals | Sorted, inside rib length, positive heights |
| UT-09 | Bumper spots (both halves) | Bumper shape (half disc or round) vs. parts, peg holes, slots | ≥ 0.5 mm from parts and peg holes; a slot covers ≤ 25 % of a bumper; fully on the PCB |
| UT-10 | Bumpers per rib | Data | ≥ 3 per rib (≥ 2 on a `short` rib) |
| UT-11 | Hug points | Clip list | ≥ 4 bottom (2/side), ≥ 6 top (3/side) |
| UT-12 | Lip vs. keycaps | Lip footprint vs. 17.5 mm cells | ≥ 0.5 mm clear |
| UT-13 | Clip strain | ε = 1.5·t·δ/L², t = `clip_beam_t` | ≤ 1.5 % (PLA, repeated; estimate, VERIFY with the filament TDS) — actual 1.43 % |
| UT-14 | Desk feet | Positions | ≥ 8, inside outline, span both ends and front/back |
| UT-15 | Mesh validity (L, R) | trimesh | One watertight, consistently wound body |
| UT-16 | Bed fit (L, R) | Bounding box | ≤ 246 × 246 mm (X2D 256 − 10), z ≤ 256 |
| UT-17 | Print orientation (L, R) | Faces at z = 0 | Flat base ≥ 50 % of plan area |
| UT-18 | Support-free (L, R) | Down-facing area above bed | < 150 mm² (lips only; foot-recess bridges excluded) |
| UT-19 | Mass budget | Volume × 1.27 g/cm³ | 30–120 g per half |
| UT-20 | Slim front | Front vertices | ≤ floor + clearance + PCB; wall top never above PCB top |
| UT-21 | Tilt | Plane fit on wall tops | Equals `tilt` ± 0.05° |
| UT-22 | Rib bumpers beside the diodes | `data/rib_layout.json` columns vs. data | One bumper per key; rib parallel to the column; round side to local −x ("D" from the bottom); straight edge `diode_gap` … +0.5 mm (1.5–2.0) from the key's diode; ≥ `front_shift` − 0.2 mm to the front of the diode centre; `skip_keys` get no bumper |
| UT-23 | Symmetry | Risers, side/edge pads, full posts vs. mirrored left; rib columns | Equal within 1 µm; half discs mirrored (angles sum to 180°); posts round; same rib columns on both halves |
| UT-25 | Central risers | Left risers vs. nearest key and its diode | Straight edge parallel to the key column; round side away from the diode; 1.5–2.0 mm from it (right risers: UT-23 mirror) |
| UT-26 | Wrist-rest locks | `wrist_locks` vs. outline and clip beams | ≥ 2 per half; on the front edge; mirrored; normal outward; housing with its end ramps + 1 mm clear of every clip beam; no PCB part above the inner housing |
| UT-27 | Rib legs | `rib_legs` vs. rib ends, wall band, clip beams | One leg per rib end pulled back from a clip; starts at the rib end, ends in the wall, clear of every beam + slits (0.3 mm) |
| UT-28 | Battery bay | `battery_bay` vs. posts, risers, MCU pins | Corners = 2 front posts + 4 central risers; symmetric; > 2500 mm²; contains the MCU pin field |
| UT-29 | Dust shields | Half-ring footprint behind each clip tip slit vs. PCB parts | No PCB part above any shield |
| UT-24 | Bumper on a part | Bumper shape vs. part outlines | Pad drop = tallest part under the bumper (0 on bare PCB) |

## Integration tests — `tests/test_integration_assembly.py`

| ID | Test | Method | Pass criteria |
|---|---|---|---|
| IT-01 | Halves overlap | L ∩ R | < 0.01 mm³ |
| IT-02 | Seam | Bounds + probes in the gap | Right starts at `tab_clear`, tabs reach `tab_depth`, gap open |
| IT-03 | PCB fit | Case ∩ tilted PCB solid | < 0.05 mm³ |
| IT-04 | Underside parts (×6: socket, diode, shaft, MCU pins, encoder, misc pins) | Case ∩ tilted envelopes | < 0.05 mm³ each |
| IT-05 | Clips hold the PCB | Point probes at every clip | Material above the PCB top face, none inside the board |
| IT-06 | Clip beams free | Probes in floor slit + tip slit | No material (beam can flex) |
| IT-07 | Bumper stack | Ray from PCB down inside each bumper | Pad top = bumper height − preload (1.8 ± 0.08 mm) |
| IT-08 | Battery | Battery box ∩ case / PCB / pins | < 0.05 mm³; bay within 30 mm of the notch (top centre) |
| IT-09 | USB relief | Probes at the notch wall | No material within 2 mm below PCB top; wall present below |
| IT-10 | Edges covered | Probes along the outline, clip beam spans skipped (recessed on purpose) | ≥ 90 % of edge length has wall beside it |
| IT-11 | Keycaps | Pressed caps (3 mm travel) ∩ case | < 0.05 mm³ |
| IT-12 | Clearance budget | Encoder / battery vs. PCB plane | > 0.5 mm |
| IT-13 | **Negative control** | PCB sunk 1 mm below the bumper plane | Must collide (> 1 mm³) — proves IT-03 can fail |
| IT-14 | **Negative control** | Sockets reaching 0.5 mm below the rib tops | Must collide (> 0.5 mm³) — proves IT-04 can fail |
| IT-15 | Trial cut (skipped unless `trial_cut` was exported on request) | `trial_cut` STL bounds + ray from PCB down at each pad in `trial_x` | x = `trial_x`; back wall and full height kept; no pad cut by the box; every left rib pad wholly in the strip at 1.8 ± 0.08 mm (skipped if the STL for the tilt is not exported) |
| IT-16 | Rib drop | Ray from the PCB down at the rib centre line between two bumpers | Rib top at `rib_gap` + `rib_drop` = 4.8 ± 0.1 mm under the PCB (≥ 12 probes); pads stay at 1.8 (IT-07) |
| IT-17 | Wrist-rest locks | Point probes in each channel at 3 heights + above the channel top | Channel centre, back corner, mouth and lip tip empty (open through the floor, round lips); nothing outside the wall face; beside the mouth and behind the channel solid; closed roof 2 mm below the PCB; both housing ends are curved ramps (solid low, empty at half height); a click bump on each slanted face (solid at bump height, open above) |
| IT-18 | Rib legs printed | Ray from the PCB down at each leg segment middle | Leg top at `rib_gap` + `rib_drop` ± 0.15 mm |
| IT-19 | Battery rim | Ray down midway between neighbouring bay supports | Rim top at `floor_t` + `battery_rim_h` (≥ 4 probes) |
| IT-20 | Outer top edge | Probe pairs at 40 points around the outer wall (clip heads and split line skipped) | The sharp corner point (0.15 mm in, 0.15 mm down) is empty; a point r + 0.3 mm down is solid |
| IT-21 | Dust shields | Probes at each clip tip slit, 1.5 mm above the floor | Shield apex solid (unless trimmed at a rib leg; ≥ 8 of 10); inside of the ring and both end gaps to the wall empty |
| IT-22 | Clip heads | Probes at each of the 12 clip heads | 2 side clips present; head body solid; outer top corner and lip/slope corner empty (rounds); S-curve middle solid 0.3 mm under and empty 0.3 mm over its height; plain wall height past the head; slit top edge rounded, wall beside it solid |
| IT-23 | Battery floor pocket | Probes inside the bay rim | Open 0.3 mm above the pocket floor, solid 0.3 mm below it |

## Physical tests (manual, before/after the full print)

| ID | Test | Method | Pass criteria |
|---|---|---|---|
| PT-01 | Clip coupon | Export on request (`--part clip_test`), print `stl/5deg/test/clip_test_coupon_5deg`, snap the PCB edge in/out 10× | Clicks in by hand, no whitening/cracks, holds PCB flat |
| PT-00 | Trial cut (5°) | Export on request (`--part trial_cut`), print `stl/5deg/test/trial_cut_5deg`, stick the half bumpers on, lay the PCB on, measure angle + pad contact | Every bumper touches only bare PCB (no diode, solder joint or socket), no part hits a rib, `tilt` ± 0.5° |
| PT-02 | Envelope check | Blu-Tack balls on 3 rib notches + 2 pads, press PCB, measure imprint | ≥ 0.3 mm air over every part (validates `Envelope`) |
| PT-03 | Seam | Join halves on a flat surface | Step ≤ 0.2 mm, no rocking on the feet |
| PT-04 | PCB seating | Install PCB | All 12 clips engaged, PCB flush with wall tops (≤ 0.2 mm) |
| PT-05 | Rattle | Shake + tap every column | No PCB-to-case clicks |
| PT-06 | Tilt | Phone inclinometer on the keycaps | `tilt` ± 0.5° |
| PT-07 | Battery | Install battery + PCB | No pressure on the cell, wires reach B+/B− without strain |
| PT-08 | USB | Plug USB-C while installed | Plug seats fully, no wall contact |
| PT-09 | Controls | Power switch + encoder | Operable with the case on |
| PT-10 | Typing feel | Bottom out keys mid-column, all columns | No visible flex or creak |
| PT-11 | Removal | Unclip the PCB 5× | No clip damage |

## Traceability (requirement → tests)

| Requirement | Tests |
|---|---|
| Tilt 5–15° from the bottom | UT-21, PT-06 (5° exported and tested; other tilts on demand) |
| Support lines parallel to the key columns, 3 mm below the pads; bumpers beside the diodes ("D" from the bottom), 1.5 mm from them and 0.9 mm to the front of the diode centre, none at the column-5 front key; rib ends joined to the back wall past the clip beams; central risers parallel to the nearest column, mirrored; full posts mirrored; all bumpers on empty PCB; side-notch and clip-edge pads lock the sides | UT-06..UT-10, UT-22..UT-25, UT-27, IT-04, IT-07, IT-14..IT-16, IT-18, PT-00, PT-02, PT-10 |
| Wrist-rest locks on the front edge, ≥ 2 per half: dovetail channels inside the wall, inserted from below through the floor, top ≥ 1 mm (2 mm used) below the PCB, round mouth lips, a click bump on each slanted face near the entrance | UT-26, IT-17 |
| Outer top edge of all walls rounded (r 1 mm) | IT-20 |
| Dust shield behind each clip tip slit: free half ring, open side to the slit, 0.5 mm from the wall, top level with the support pads, trimmed 0.5 mm short of rib legs | UT-29, IT-21 |
| 12 snap clips (front pair moved 10 mm toward the edge middle, 1 side clip per half); every clip head merges into the wall top (3 mm flat + 5 mm S-curve each side, same outer round as the wall, lip/slope round, tapered lip ends); tip slit 4.1 mm further out with rounded edges | IT-22, UT-12 |
| Stiffer PLA case: walls 2.0 mm (5 lines), floor 2.0 mm (10 layers), clip beams recessed to 1.4 mm (≤ 1.5 % strain), 2 left-right spines per half at rib height | UT-13, IT-04, IT-06, IT-03 |
| More battery height: 1.0 mm floor pocket in the bay + PCB 1 mm higher (`front_clear` 4.0); battery room 6.3 → 8.3 mm at 5° (estimate) | IT-08, IT-23 |
| Battery bay joins the central 4 risers and 2 front posts | UT-28, IT-19, IT-08 |
| Outputs grouped per tilt: `stl/<t>deg/`, `docs/img/<t>deg/`, `blender/<t>deg/`; `make all` builds 5° and 8° | all tests (`conftest.stl()` reads `stl/<t>deg/`), `make test` on both tilts |
| Bottom covers as separate Blender objects (hide to see inside) | `blender/build_blend.py` (collection "Bottom covers") |
| Slim LiPo space near top centre | IT-08, IT-12, PT-07 |
| Cover all edges | IT-10, UT-20 |
| ≥ 4 hug points bottom (2/side), ≥ 6 top | UT-11..UT-13, IT-05, IT-06, PT-01, PT-04, PT-11 |
| OpenSCAD + Blender | `scad/`, `blender/` (built from the same STLs the tests use) |
| As slim as possible | UT-20 (front = stack-up minimum) |
| Desk bumpers | UT-14, PT-03 |
| Multiple print-outs | UT-15..UT-18, IT-01, IT-02, PT-03 |
| Documentation: every relative Markdown link and `#anchor` resolves | `tools/check_links.py` (`make links`), run before every docs PR |

---

[← Agentic workflow](agentic-workflow.md) · [↑ Docs home](../index.md) · [Contributing →](../../CONTRIBUTING.md)
