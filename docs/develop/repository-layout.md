[Home](../index.md) › Develop › Repository layout
[← Regenerate](regenerate.md) · [↑ Docs home](../index.md) · [Versioning →](versioning.md)

# Repository layout

```
chocofly-case/
├─ README.md                     short entry page
├─ CONTRIBUTING.md               PR, branch, commit and definition-of-done rules
├─ .github/pull_request_template.md
├─ scad/chocofly_case.scad       source of truth (Customizer: part, tilt, …)
├─ scad/chocofly_pcb_data.scad   generated board data (outline, ribs, pads, clips, feet)
├─ data/rib_layout.json          hand-placed support layout -> tools/manual_ribs.py
├─ data/pcb_data.json            generated board data (tests)
├─ data/pcb_showcase.json        real pads / parts / bumpers for Blender
├─ stl/5deg/  stl/8deg/          print parts + reference meshes (test/ = coupons, on request)
├─ docs/index.md                 documentation home (reading order)
├─ docs/build/                   materials, print, assembly
├─ docs/design/                  design summary, one page per feature, parameters
├─ docs/develop/                 dependencies, regenerate, layout, versioning, test plan, workflow
├─ docs/img/5deg/  8deg/         Blender renders
├─ docs/img/assembly/            build photos
├─ blender/build_blend.py        builds blender/<t>deg/*.blend (not in git)
├─ tools/                        KiCad parser, layout planner, STL exporter, fetch script, link checker
├─ tests/                        60 unit + integration tests (pytest)
├─ vendor/chocofly/              PCB source, git submodule at v3.0
├─ LICENSE                       MIT
└─ TODO.md                       open work
```

The test list is in [Test plan](test-plan.md).

---

[← Regenerate](regenerate.md) · [↑ Docs home](../index.md) · [Versioning →](versioning.md)
