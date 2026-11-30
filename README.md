# Chocofly case v3.0 — tilted bottom case

**Case version: 3.0** ([versioning](docs/develop/versioning.md)) · for the [Chocofly v3.0](https://github.com/vlkv/chocofly) PCB (304 × 133.5 mm)

Parametric bottom case for the Chocofly v3.0 PCB: two PLA prints, sized for a Bambu Lab X2D (256 mm bed).
The geometry comes from the real KiCad board, not from photos. `tools/extract_pcb.py` extracts the outline,
the key positions and the underside parts (transform checked against the fab drill file, < 1 µm).
Two tilts are built: **5°** and **8°**.

| Printed v3.0 (5°) | Render (8°) |
|---|---|
| <img src="docs/img/assembly/final.jpeg" width="400" alt="Assembled keyboard, top view"> | <img src="docs/img/8deg/render_case_8deg.png" width="400" alt="Case render, 8 degrees"> |

## Quick start

1. Buy the parts in [Materials](docs/build/materials.md).
2. Print `stl/5deg/chocofly_case_{left,right}_5deg.stl` (or `stl/8deg/`) with the [Print](docs/build/print.md) settings.
3. Assemble the case: [Assembly](docs/build/assembly.md).
4. To change the design, read the [Design summary](docs/design/summary.md) and the [Key parameters](docs/design/parameters.md).
5. To rebuild everything: `pip install -r requirements.txt && git submodule update --init && make all` ([Regenerate](docs/develop/regenerate.md)).

## Documentation

| Build | Design | Develop |
|---|---|---|
| [Materials](docs/build/materials.md) | [Design summary](docs/design/summary.md) | [Dependencies](docs/develop/dependencies.md) |
| [Print](docs/build/print.md) | [Key parameters](docs/design/parameters.md) | [Regenerate](docs/develop/regenerate.md) |
| [Assembly](docs/build/assembly.md) | [Assumptions](docs/design/assumptions.md) | [Test plan](docs/develop/test-plan.md) |

All pages in reading order: [docs home](docs/index.md). Open work: [TODO](TODO.md). Rules for changes: [Contributing](CONTRIBUTING.md).

---

License: [MIT](LICENSE), © 2026 Emrah URHAN.
Credits: Chocofly by Vitaly Volkov (MIT). Board data in `scad/chocofly_pcb_data.scad` and `data/*.json` is derived from it.
