# Chocofly case v3.0 (for the Chocofly v3.0 PCB) — build pipeline
# Every tilt-specific output goes to a <tilt>deg folder:
#   stl/<t>deg/   docs/img/<t>deg/   blender/<t>deg/
TILTS   ?= 5 8
PCB     ?= vendor/chocofly/pcb/chocofly.kicad_pcb
PYTHON  ?= python3

# Use the command on PATH; else fall back to the macOS app bundle.
OPENSCAD  ?= $(or $(shell command -v openscad 2>/dev/null),/Applications/OpenSCAD-2021.01.app/Contents/MacOS/OpenSCAD)
BLENDER   ?= $(or $(shell command -v blender 2>/dev/null),/Applications/Blender.app/Contents/MacOS/Blender)
KICAD_CLI ?= $(or $(shell command -v kicad-cli 2>/dev/null),/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli)

.PHONY: all data ribs stl blend showcase test links clean
all: data stl test blend          ## full build for every tilt in TILTS

$(PCB):
	tools/fetch_chocofly.sh

data: $(PCB)                      ## KiCad -> scad/chocofly_pcb_data.scad + data/pcb_data.json + docs/img/layout_plan.png
	$(PYTHON) tools/extract_pcb.py --pcb $(PCB)
	$(PYTHON) tools/manual_ribs.py   ## hand-placed ribs (data/rib_layout.json)

ribs:                             ## re-apply data/rib_layout.json without the KiCad file
	$(PYTHON) tools/manual_ribs.py

stl:                              ## stl/<t>deg/: print parts + reference meshes
	$(PYTHON) tools/export_stl.py --openscad "$(OPENSCAD)" --tilt $(TILTS)

test:                             ## unit + integration tests on stl/<t>deg/
	@for t in $(TILTS); do echo "== tilt $$t"; CHOCOFLY_TILT=$$t $(PYTHON) -m pytest -q -p no:warnings tests || exit 1; done

links:                            ## check relative links and #anchors in every *.md
	$(PYTHON) tools/check_links.py

showcase: $(PCB)                  ## real PCB for Blender: verify/real_pcb.glb + data/pcb_showcase.json
	mkdir -p verify
	"$(KICAD_CLI)" pcb export glb --force -o verify/real_pcb.glb $(PCB)
	$(PYTHON) tools/pcb_showcase.py --pcb $(PCB)

blend:                            ## blender/<t>deg/*.blend + docs/img/<t>deg/ renders
	@for t in $(TILTS); do echo "== tilt $$t"; \
	  "$(BLENDER)" -b --factory-startup -P blender/build_blend.py -- --tilt $$t --render || exit 1; done

clean:                            ## delete generated STLs and Blender backups (keeps the .blend files)
	rm -rf $(foreach t,$(TILTS),stl/$(t)deg)
	find blender -name '*.blend1' -delete
