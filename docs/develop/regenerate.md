[Home](../index.md) › Develop › Regenerate
[← Dependencies](dependencies.md) · [↑ Docs home](../index.md) · [Repository layout →](repository-layout.md)

# Regenerate

Install the [Dependencies](dependencies.md) first.

```sh
pip install -r requirements.txt
git submodule update --init       # PCB source (or: tools/fetch_chocofly.sh)
make all                          # data -> stl -> test -> blend, for TILTS="5 8"
make stl test TILTS=8             # one tilt only
make ribs                         # re-apply data/rib_layout.json (no KiCad file needed)
make showcase                     # real PCB for Blender (needs kicad-cli)
make links                        # check the relative links in all Markdown files
```

| Target | Output | In git |
|---|---|---|
| `data` | `scad/chocofly_pcb_data.scad`, `data/pcb_data.json`, `docs/img/layout_plan.png` | yes |
| `stl` | `stl/<t>deg/*_<t>deg.stl` | yes |
| `test` | — | — |
| `blend` | `blender/<t>deg/chocofly_case_<t>deg.blend`, `…_showcase_<t>deg.blend`, `docs/img/<t>deg/render_*.png` | renders only |
| `showcase` | `verify/real_pcb.glb`, `data/pcb_showcase.json` | the JSON only |
| `links` | — (report of broken relative links and anchors) | — |

## Blender files

In the `.blend` file, each case half is split at the floor top into `case_left/right` and
`bottom_cover_left/right` (collection **Bottom covers**). Hide that collection to see inside the case.
Each half is still one print. The showcase file has the covers hidden: you see the bumper touch points
and the PCB underside from below.

---

[← Dependencies](dependencies.md) · [↑ Docs home](../index.md) · [Repository layout →](repository-layout.md)
