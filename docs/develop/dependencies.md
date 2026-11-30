[Home](../index.md) › Develop › Dependencies
[← Assumptions](../design/assumptions.md) · [↑ Docs home](../index.md) · [Regenerate →](regenerate.md)

# Dependencies

Install these tools before you [regenerate](regenerate.md) the outputs.

| Tool | Version used | Minimum | Needed for | Note |
|---|---|---|---|---|
| Python | 3.15.2 | 3.10 (estimate) | all scripts and tests | `pip install -r requirements.txt` |
| numpy, scipy, shapely, trimesh, manifold3d, mapbox_earcut, rtree, matplotlib, pytest | — | as in [requirements.txt](../../requirements.txt) | geometry, plots, tests | |
| OpenSCAD | 2021.01 | 2021.01 | `make stl` | the Makefile uses `openscad` on PATH, else `/Applications/OpenSCAD-2021.01.app` |
| Blender | 5.2.3 LTS | 4.0 (VERIFY THIS) | `make blend` | `blender` on PATH, else `/Applications/Blender.app` |
| KiCad (`kicad-cli`) | 8.0.6 | 8.0 (estimate) | `make showcase` only | `kicad-cli` on PATH, else `/Applications/KiCad` |
| git | any | | `tools/fetch_chocofly.sh` (PCB source, tag `v3.0`) | also a submodule: `git submodule update --init` |
| make | any | | the build | |

Override any tool path: `make OPENSCAD=/path/to/openscad BLENDER=/path/to/blender …`.

---

[← Assumptions](../design/assumptions.md) · [↑ Docs home](../index.md) · [Regenerate →](regenerate.md)
