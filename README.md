# Chocofly case v3.0 — tilted bottom case

**Case version: 3.0** ([versioning](#12-versioning)) · for the [Chocofly v3.0](https://github.com/vlkv/chocofly) PCB (304 × 133.5 mm)

[Materials](#2-materials) · [Dependencies](#3-dependencies) · [Print](#4-print) · [Assembly](#5-assembly) · [Regenerate](#9-regenerate) · [TODO](TODO.md) · [Test plan](TEST_PLAN.md) · [License](LICENSE)

## Contents

1. [Overview](#1-overview)
2. [Materials](#2-materials)
3. [Dependencies](#3-dependencies)
4. [Print](#4-print)
5. [Assembly](#5-assembly)
6. [Design summary](#6-design-summary)
7. [Key parameters](#7-key-parameters)
8. [Changing the ribs](#8-changing-the-ribs)
9. [Regenerate](#9-regenerate)
10. [Assumptions to verify on your build](#10-assumptions-to-verify-on-your-build)
11. [Repository layout](#11-repository-layout)
12. [Versioning](#12-versioning)

## 1. Overview

Parametric bottom case for the Chocofly v3.0 PCB: two PLA prints, sized for a Bambu Lab X2D (256 mm bed).
The geometry comes from the real KiCad board, not from photos. `tools/extract_pcb.py` extracts the outline,
the key positions and the underside parts (transform checked against the fab drill file, < 1 µm).
Two tilts are built: **5°** and **8°**.

| Printed v3.0 (5°) | Render (8°) |
|---|---|
| <img src="docs/img/assembly/final.jpeg" width="400" alt="Assembled keyboard, top view"> | <img src="docs/img/8deg/render_case_8deg.png" width="400" alt="Case render, 8 degrees"> |

[↑ Contents](#contents)

## 2. Materials

| Qty | Part | Size | Where it goes |
|---|---|---|---|
| 18 | Self-adhesive silicone bumper, **cut in two halves** → 36 half bumpers | Ø7 × 2.0 mm | between the PCB and the inner support towers: 22 rib pads + 14 risers, edge and notch pads ([step 2](#5-assembly)) |
| 3 | Same bumper, used whole | Ø7 × 2.0 mm | the 3 round posts: 2 encoder areas + 1 centre post ([step 2](#5-assembly)) |
| **21** | **Total Ø7 × 2 mm bumpers to buy** | 0.2 mm preload under the PCB | |
| 10 | Self-adhesive non-slip rubber foot | Ø10 mm; the seat is Ø10.5 × 0.6 mm deep | case bottom ([step 3](#5-assembly)) |
| 1 | LiPo + foam tape | up to ~50 × ~39 × ~7 mm for larger batteries; **recommended thickness below 6 mm** (e.g. 503035: 30 × 35 × 5 mm) | battery bay ([step 3](#5-assembly)) |
| — | CA glue (optional) | | dovetails between the halves ([step 1](#5-assembly)) |

🟡 The foot height is not set by the case: any height works. 2.5–3 mm is common (estimate; VERIFY THIS against the part you buy).

[↑ Contents](#contents)

## 3. Dependencies

| Tool | Version used | Minimum | Needed for | Note |
|---|---|---|---|---|
| Python | 3.15.2 | 3.10 (estimate) | all scripts and tests | `pip install -r requirements.txt` |
| numpy, scipy, shapely, trimesh, manifold3d, mapbox_earcut, rtree, matplotlib, pytest | — | as in [requirements.txt](requirements.txt) | geometry, plots, tests | |
| OpenSCAD | 2021.01 | 2021.01 | `make stl` | the Makefile uses `openscad` on PATH, else `/Applications/OpenSCAD-2021.01.app` |
| Blender | 5.2.3 LTS | 4.0 (VERIFY THIS) | `make blend` | `blender` on PATH, else `/Applications/Blender.app` |
| KiCad (`kicad-cli`) | 8.0.6 | 8.0 (estimate) | `make showcase` only | `kicad-cli` on PATH, else `/Applications/KiCad` |
| git | any | | `tools/fetch_chocofly.sh` (PCB source, tag `v3.0`) | also a submodule: `git submodule update --init` |
| make | any | | the build | |

Override any tool path: `make OPENSCAD=/path/to/openscad BLENDER=/path/to/blender …`.

[↑ Contents](#contents)

## 4. Print

| Setting | Value |
|---|---|
| Material | PLA |
| Layer height | 0.2 mm |
| Wall loops | **5** (walls = 2.0 mm; the clip beams are recessed to 1.4 mm = solid lines) |
| Infill | 15 % |
| Supports | none |
| Elephant-foot compensation | 0.15 mm |
| Files | `stl/5deg/chocofly_case_{left,right}_5deg.stl` or `stl/8deg/…_8deg.stl` |

Flat heights are whole 0.2 mm layers (floor 2.0, foot pockets 0.6, seam strip 1.0, battery rim 2.4,
rail lead-in 0.4, rail bumps at 1.0). The outer round is cut in 0.2 mm steps. Narrow gaps are wider than one
0.4 mm line (slits 0.6, shield gap 0.5). `lip_clear` (0.1) is half a layer: it prints as 0 or 0.2 mm, so
check the snap with the coupon.

**Clip coupon.** Export it on request (`python3 tools/export_stl.py --tilt 5 --part clip_test`), print
`stl/5deg/test/clip_test_coupon_5deg.stl` (≈ 10 min) and check it ([TEST_PLAN PT-01](TEST_PLAN.md#physical-tests-manual-beforeafter-the-full-print)).

**Trial cut.** `stl/5deg/test/trial_cut_5deg.stl` is a full-depth strip of the left half
(`trial_x` = −142 … −22 mm): the 4 ribs, 11 pads, front and back walls and 5 clips. Print it to check the
supports and the tilt before the full half ([TEST_PLAN PT-00](TEST_PLAN.md#physical-tests-manual-beforeafter-the-full-print)). Export it with
`python3 tools/export_stl.py --tilt 5 --part trial_cut [-D 'trial_x=[-142,-22]']`.

[↑ Contents](#contents)

## 5. Assembly

**Step 1 — Join the halves.** The dovetails drop in vertically. Glue is optional, but glue the y = 52
dovetail if you use the battery pocket (it is 1.0 mm thick there).

<img src="docs/img/assembly/inner-1.jpeg" width="400" alt="Empty printed case, PCB and the sheet of bumpers">

**Step 2 — Put on the PCB bumpers.** Cut 18 bumpers in two halves. Put a half bumper on each half pad:
the straight cut edge goes on the pad's straight side (on the ribs it faces the diode). Put a whole bumper on
each of the 3 round posts. See [Materials](#2-materials).

<img src="docs/img/assembly/inner-2.jpeg" width="400" alt="One case half with the half bumpers on all pads">

**Step 3 — Put on the feet and the battery.** Put the 10 non-slip feet in the recesses on the bottom.
Put the battery in the bay with foam tape.

<img src="docs/img/assembly/bottom.jpeg" width="400" alt="Case bottom with the 10 feet, and the sheet of feet">

**Step 4 — Put in the PCB.** Lay the PCB on and push down along the edges until all 12 clips click.
To remove it, bend the top clips outwards.

<img src="docs/img/assembly/final.jpeg" width="400" alt="Assembled keyboard">

[↑ Contents](#contents)

## 6. Design summary

| Item | Implementation |
|---|---|
| Tilt | `tilt` 5–15° (SCAD default 8°; 5° and 8° are built), back raised; flat base, walls vertical, PCB plane tilted |
| Height | Front tip 7.6 mm total (2.0 floor + 4.0 clearance + 1.6 PCB); back 19.2 mm at 5°, 26.2 mm at 8° |
| Edges | Wall around the whole outline, flush with the PCB top face (≥ 90 % of the edge covered; USB/switch reliefs only) |
| Hug points | 12 snap clips: 4 on the front edge (2/side, at 36 % and 64 % of the slanted edge), 6 on the top edge (3/side), 2 on the outer side edges (1/side, mid-edge). Horizontal flex beams in the wall, recessed on the inner side to 1.4 mm (the wall is 2.0 mm), 1.43 % strain (PLA limit ≈ 1.5 %, estimate — VERIFY against the filament TDS), 0.6 mm lip, ≥ 2.9 mm from keycaps. Each clip head is part of the wall top: 3 mm flat in the middle (1.3 mm above the wall top), then a 5 mm S-curve down to the wall top on both sides, with the same r 1 mm outer round as the wall, so it merges into the wall with no seam. The lip over the PCB tapers with a round at both ends and has an r 0.5 mm round between its top and the snap slope. The beam is 4.1 mm longer on the tip side, so the tip slit sits where the wall top is plain again; the slit's top and outer edges have an r 0.3 mm round. The lip-to-root distance is unchanged (same bending strain). Behind each tip slit a free-standing **dust shield** (half ring, inner r 1.5 mm, 0.8 mm thick, open side toward the slit) stands on the floor, 0.5 mm from the wall, its top level with the support pad tops (1.8 mm under the PCB, no bumper); at L:top_flat and L:top_slant:0.22 it is trimmed 0.5 mm short of the rib leg |
| Stiffening spines | 2 per half, mirrored, **left-right** at rib height (4.8 mm under the PCB, following the tilt): A at y = 20 from x = ∓106.4 to ∓2.5 (both ends free: the slanted front edge is taken by the front clip beams and the wrist locks, so a horizontal spine cannot join it), B at y = 95 from the outer side wall to x = ∓46.8 (it runs into rib L:3 / R:3 and its leg to the back wall). They cross the column ribs and form a grid with the 2.0 mm floor. Walls are 2.0 mm (5 lines). |
| Support lines | 3 ribs per half, under key columns 1, 3 and 5 (counted from the outer edge), each **parallel to its key column**. The ribs follow the diodes, so the right ribs are not exact x-mirrors of the left ones (the board uses the same switch footprint on both halves). Rib top 4.8 mm under the PCB (`rib_drop` = 3 mm below the pad tops), so it clears every part without notches; the pads keep their height. The back ends of L:1, L:2, L:3, R:1 and R:2 stop short of a top snap clip's flex beam; each has a **leg to the back wall**: a diagonal 3 mm inside the PCB edge, then straight into the wall, ≥ 1.5 mm past the beam's slits (sideways 10.6 / 11.2 / 4.5 / 1.4 / 2.2 mm), so the clips still flex |
| PCB bumpers | Per half: 11 rib bumpers + 2 risers + 1 side-notch pad + 4 edge pads, all **half of a Ø7 × 2 mm bumper**; plus 3 **full Ø7 posts** for the whole board. Rib bumpers: one per key, beside its THT diode; straight edge parallel to the column, 1.5 mm from the diode envelope (≈ 1.8 mm from the glass body), round side away from the diode, so each reads as a **"D" seen from the bottom on both halves**. Along the column each bumper sits 0.9 mm to the front of the diode centre, beside the Z-shaped hot-swap socket. The front key of column 5 (L:3, R:3) has no bumper. Risers at (±31.0, 73.4) and (±37.8, 45.1), no rib: straight edge parallel to the nearest key column, 1.5 mm from the left diodes, round side away; the right risers are exact mirrors. Full posts at (±26.55, 31.7), on the unpopulated encoder areas, and (0, 4.6) on the centre line, where each case half prints half of the pad. Edge and side-notch pads: straight edge along the PCB edge, round side inward. 0.2 mm preload. Every bumper sits on empty PCB: ≥ 0.5 mm from parts, solder surfaces and peg holes. 🟡 The top-row rib bumpers bridge a PCB slot (≤ 25 % of the bumper area); there is no slot-free spot beside those diodes |
| Battery | Bay under the nice!nano, top centre: a 2.4 × 1.2 mm rim through the 2 front full posts (±26.55, 31.7) and the 4 central risers; the notch wall closes the back. About 75 × 41 mm (estimate). A 1.0 mm floor pocket inside the rim gives more height: 3.3 mm air above a 5 mm cell at 5° (max cell ≈ 7.8 mm), 6.5 mm at 8° (≈ 11 mm). The battery room takes a battery up to ~50 × ~39 × ~7 mm; the recommended thickness is below 6 mm. Battery model 503035 (30 × 35 × 5) |
| Desk feet | 10 recessed seats Ø10.5 × 0.6 mm |
| Split | Left/right at x = 0, 3 dovetails + raised seam strip; each half ≈ 159 × 137 mm. PLA solid (STL volume × 1.24 g/cm³; the slicer gives the exact value): 62.9 / 61.8 g at 5°, 72.7 / 71.4 g at 8° |
| Openings | USB plug relief in the notch wall (2 mm), power-switch finger relief (1 mm) |
| Wrist-rest locks | 2 per half on the slanted front wall (15 % and 85 % of the edge, from the centre end), clear of the snap clips. A housing **inside** the front wall (12 mm full-height core; both ends run down to the floor as a concave curve, radius = housing height, at most 5 mm long (elliptic when taller) so the ramp stays clear of the clips; top edges r 0.5 mm; it reaches 2.5 mm under the PCB edge, no PCB part above it) carries a **vertical dovetail channel** (mouth 6 mm in the flat outer wall face, back 9 mm, 3 mm deep). The channel is open through the floor (0.4 mm entry chamfer) and closed at the top, 2 mm below the PCB bottom; the housing roof is 1 mm thick. The mouth lips have a 0.5 mm round. Each slanted channel face carries a **click bump** near the entrance (half-round ridge r 0.6 mm, 0.3 mm high, centre 1 mm above the case bottom): 0.1 mm interference per side with the rail. The rest's rail needs a matching groove (0.4 mm deep, same height) for a real click; without it the bumps only add friction. Put the wrist rest on the desk and lower the keyboard onto it: the rails go into the channels from below, locked in x and y. Rail height at 5°: ≈ 3.4 mm at the two front locks, ≈ 9 mm at the outer locks (estimate). The rest's rail: 5.6 / 8.6 / 2.8 mm (0.2 mm clearance per side, estimate) |

[↑ Contents](#contents)

## 7. Key parameters

All in `scad/chocofly_case.scad`.

| Parameter | Default | Note |
|---|---|---|
| `tilt` | 8 | degrees, 5–15 |
| `pcb_t` | 1.6 | measure your board |
| `front_clear` | 4.0 | floor→PCB at the front; tallest part is ~2.3 mm (+1 mm for battery room) |
| `battery_pocket` | 1.0 | floor pocket inside the battery rim (1.0 mm floor stays; full floor under the bay posts). The battery is centred on the split, so the y = 52 dovetail is 1.0 mm thick there: glue the halves |
| `pcb_bumper_d` / `_h` | 7 / 2.0 | bumper size; positions come from `tools/manual_ribs.py` (`BUMPER`), change both together |
| `pcb_bumper_half` | true | half-disc pads; `false` = round pads |
| `desk_bumper_d` / `desk_bumper_recess` | 10 / 0.6 | desk foot diameter, seat depth (the seat is 0.5 mm wider) |
| `battery` | [30, 35, 5] | the SCAD echoes a warning if it hits the MCU pins |
| `lip_overlap`, `clip_len` | 0.6, 14 | retention vs. insertion force |
| `center_posts` | true | extra support under the thumbs |
| `rib_drop` | 3.0 | rib top below the pad tops |
| `wrist_lock` | [6, 9, 3] | dovetail channel: mouth, back width, depth |
| `wrist_boss_w` / `wrist_back` | 12 / 1.4 | inner housing core width along the edge (+ a curved ramp at each end), housing wall behind the channel |
| `wrist_top_r` | 0.5 | round on the housing top edges |
| `wrist_ramp_max` | 5 | max ramp length at each housing end |
| `shield_r` / `shield_t` | 1.5 / 0.8 | dust shield behind each clip tip slit: inner radius, thickness |
| `shield_gap` / `shield_top_gap` | 0.5 / 1.85 | shield ends → wall (and → rib legs), more than one 0.4 mm line; shield top → PCB bottom (= `rib_gap` + 0.05, level with the support pads; 0.05 lower so it never shares a face with a pad) |
| `clip_flat` / `clip_ramp_l` | 3 / 5 | clip head: flat top length, S-curve length each side |
| `clip_tip_ext` | 4.1 | beam extension past the lip on the tip side (= clip_flat/2 + clip_ramp_l − clip_lip_w/2 + 0.1) |
| `lip_round` / `slit_round_r` | 0.5 / 0.3 | round between lip top and snap slope; round on the tip slit edges |
| `wall_t` / `floor_t` | 2.0 / 2.0 | wall (5 lines) and floor (10 layers), PLA |
| `clip_beam_t` | 1.4 | snap-clip flex beam thickness (inner recess with a 55° ceiling and a 45° root taper) |
| `top_round_r` | 1.0 | round on the outer top edge of all walls (stepped, 0.2 mm steps) |
| `wrist_rail_gap` / `wrist_roof` | 2 / 1 | channel top below the PCB bottom (min 1), roof above the channel |
| `wrist_lip_r` / `wrist_lead_in` | 0.5 / 0.4 | round on the mouth lips, entry chamfer at the floor |
| `wrist_bump_r` / `_h` / `_z` | 0.6 / 0.3 / 1.0 | click bump in each channel face: radius, height out of the face, centre height |
| `trial_x` | [−142, −22] | plan x range of the `trial_cut` part |

[↑ Contents](#contents)

## 8. Changing the ribs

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

`make ribs` puts one half bumper beside the diode of each key in the column. The straight edge is
`diode_gap` from the diode for every key, so the bumpers line up, and the round side points away from
the diode. Each bumper moves `front_shift` to the front, or as far as the socket in front allows. The
socket is the real Z-shaped body from the footprint, not a box. The whole half disc stays ≥ 0.5 mm from
parts, solder surfaces and peg holes. The rib runs through the bumpers, parallel to the column,
`rib_drop` below the pad tops. A rib end that stops short of a snap clip gets a leg to the wall past the
clip beam. Risers, full posts and wrist locks must be empty on **both** halves, so they stay exact
mirrors. The battery bay rim joins the front posts and the central risers. Then run `make stl test`, and
`make showcase blend` for the Blender files ([Regenerate](#9-regenerate)).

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

[↑ Contents](#contents)

## 9. Regenerate

Install the [Dependencies](#3-dependencies) first.

```sh
pip install -r requirements.txt
git submodule update --init       # PCB source (or: tools/fetch_chocofly.sh)
make all                          # data -> stl -> test -> blend, for TILTS="5 8"
make stl test TILTS=8             # one tilt only
make ribs                         # re-apply data/rib_layout.json (no KiCad file needed)
make showcase                     # real PCB for Blender (needs kicad-cli)
```

| Target | Output | In git |
|---|---|---|
| `data` | `scad/chocofly_pcb_data.scad`, `data/pcb_data.json`, `docs/img/layout_plan.png` | yes |
| `stl` | `stl/<t>deg/*_<t>deg.stl` | yes |
| `test` | — | — |
| `blend` | `blender/<t>deg/chocofly_case_<t>deg.blend`, `…_showcase_<t>deg.blend`, `docs/img/<t>deg/render_*.png` | renders only |
| `showcase` | `verify/real_pcb.glb`, `data/pcb_showcase.json` | the JSON only |

In the `.blend` file, each case half is split at the floor top into `case_left/right` and
`bottom_cover_left/right` (collection **Bottom covers**). Hide that collection to see inside the case.
Each half is still one print. The showcase file has the covers hidden: you see the bumper touch points
and the PCB underside from below.

[↑ Contents](#contents)

## 10. Assumptions to verify on your build

| Assumption | Value used | If different |
|---|---|---|
| PCB thickness | 1.6 mm | `pcb_t` |
| Hot-swap socket height | 1.85 mm | `Envelope.socket` in `tools/case_design.py`, then `make data stl` |
| TH diode (DO-35) lying flat | 2.3 mm | `Envelope.diode` |
| Encoder roller below the PCB | ≤ 4.0 mm | `Envelope.encoder` |
| MCU header pins below the PCB | ≤ 2.0 mm (trim) | `Envelope.mcu_pins` |

[↑ Contents](#contents)

## 11. Repository layout

```
chocofly-case/
├─ scad/chocofly_case.scad       source of truth (Customizer: part, tilt, …)
├─ scad/chocofly_pcb_data.scad   generated board data (outline, ribs, pads, clips, feet)
├─ data/rib_layout.json          hand-placed support layout -> tools/manual_ribs.py
├─ data/pcb_data.json            generated board data (tests)
├─ data/pcb_showcase.json        real pads / parts / bumpers for Blender
├─ stl/5deg/  stl/8deg/          print parts + reference meshes (test/ = coupons, on request)
├─ docs/img/5deg/  8deg/         Blender renders
├─ docs/img/assembly/            build photos
├─ blender/build_blend.py        builds blender/<t>deg/*.blend (not in git)
├─ tools/                        KiCad parser, layout planner, STL exporter, fetch script
├─ tests/                        60 unit + integration tests (pytest)
├─ vendor/chocofly/              PCB source, git submodule at v3.0
├─ LICENSE                      MIT
├─ TEST_PLAN.md                  test list, method, pass criteria, physical tests
└─ TODO.md                       open work
```

[↑ Contents](#contents)

## 12. Versioning

The case version is `MAJOR.MINOR.FIX`. The first two numbers follow the PCB version.

| Part | Set by | Example |
|---|---|---|
| `MAJOR.MINOR` | the Chocofly PCB version that the case fits | PCB v3.0 → case 3.0.x |
| `FIX` | a change to the case or the repository for the same PCB: cosmetic changes, enhancements, and repository refactorings (documentation, exports, tooling, etc.) | 3.0.0 → 3.0.1 |

- A new PCB version starts a new `MAJOR.MINOR` and sets `FIX` to 0.
- The git tag is `v` + the version, for example `v3.0.1`. The first release is tagged `v3.0` (= 3.0.0).

```
 PCB v3.0 ──► v3.0 ──► v3.0.1 ──► v3.0.2 ...    (FIX: cosmetic, enhancement, refactoring)
 PCB v3.1 ──► v3.1.0 ──► v3.1.1 ...             (new PCB: new MAJOR.MINOR)
```

[↑ Contents](#contents)

---

License: [MIT](LICENSE), © 2026 Emrah URHAN.
Credits: Chocofly by Vitaly Volkov (MIT). Board data in `scad/chocofly_pcb_data.scad` and `data/*.json` is derived from it.
