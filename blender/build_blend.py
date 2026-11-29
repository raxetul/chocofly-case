"""Build blender/<tilt>deg/chocofly_case_<tilt>deg.blend (+ _showcase_) from the OpenSCAD exports (single source of truth = scad/).

Run headless (defaults: STLs from stl/<tilt>deg/, renders to docs/img/<tilt>deg/ with --render):
    blender -b --factory-startup -P blender/build_blend.py -- --tilt 8 [--render]

The script:
  * imports case_left / case_right / pcb_ghost / battery STLs (mm -> Blender units = mm),
  * if `make showcase` ran: imports the real board (verify/real_pcb.glb, green) with its solder
    surfaces (grey), component bodies (red), the THT diodes as soldered (orange glass, black cathode band,
    leads) and the PCB bumpers (blue, half and full) from data/pcb_showcase.json,
    tilted like pcb_frame(); the simple ghost stays hidden for comparison,
  * splits each case half at z = floor_t into the case (walls, ribs, pads) and its bottom cover (the floor),
    in the "Bottom covers" collection: hide that collection to see inside the case. One print per half,
  * saves a second file, chocofly_case_showcase.blend, with the bottom covers hidden (bumpers seen from below),
  * puts them in collections ("Print parts", "Reference"), assigns materials,
  * stores the design parameters as custom properties on the scene,
  * adds the PCB outline as an editable curve (from data/pcb_data.json),
  * optionally renders preview images with Cycles (CPU),
  * saves blender/chocofly_case.blend.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys

import re

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--stl", default=None, help="STL folder (default stl/<tilt>deg)")
    ap.add_argument("--tilt", type=float, default=5.0)
    ap.add_argument("--render", nargs="?", const="auto", default="",
                    help="folder for preview PNGs (flag alone = docs/img/<tilt>deg; absent = no render)")
    ap.add_argument("--samples", type=int, default=24)
    ap.add_argument("--out", default=None, help="default blender/<tilt>deg/chocofly_case_<tilt>deg.blend")
    ap.add_argument("--real-pcb", default=os.path.join(ROOT, "verify", "real_pcb.glb"),
                    help="kicad-cli GLB export of the real board (skipped if missing)")
    ap.add_argument("--pcb-parts", default=os.path.join(ROOT, "data", "pcb_showcase.json"),
                    help="pads / parts / bumpers from tools/pcb_showcase.py (skipped if missing)")
    ap.add_argument("--showcase-out", default=None,
                    help="second .blend with the case floor cut away (default blender/<tilt>deg/"
                         "chocofly_case_showcase_<tilt>deg.blend; empty = do not build)")
    a = ap.parse_args(argv)
    tag = f"{a.tilt:g}deg"
    a.stl = a.stl or os.path.join(ROOT, "stl", tag)
    a.out = a.out or os.path.join(HERE, tag, f"chocofly_case_{tag}.blend")
    if a.showcase_out is None:
        a.showcase_out = os.path.join(HERE, tag, f"chocofly_case_showcase_{tag}.blend")
    if a.render == "auto":
        a.render = os.path.join(ROOT, "docs", "img", tag)
    for p in (a.out, a.showcase_out):
        if p:
            os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True)
    return a


def scad_params() -> dict:
    out = {}
    for line in open(os.path.join(ROOT, "scad", "chocofly_case.scad"), encoding="utf-8"):
        m = re.match(r"\s*(\w+)\s*=\s*([-\d.]+)\s*;", line)
        if m:
            out[m.group(1)] = float(m.group(2))
    return out


def frame_matrix(tilt: float, yf: float, z0: float) -> Matrix:
    """PCB frame -> desk frame; mirrors pcb_frame() in the SCAD file."""
    return (Matrix.Translation((0, yf, z0)) @ Matrix.Rotation(math.radians(tilt), 4, "X")
            @ Matrix.Translation((0, -yf, 0)))


def prisms(name: str, items, col, mat, M: Matrix):
    """One mesh from many vertical prisms (PCB frame): {outer, inner|None, z0, z1}.
    With `inner`, the prism is a ring (plated pad around its drill hole)."""
    verts, faces = [], []
    for it in items:
        outer = it["outer"][:-1] if it["outer"][0] == it["outer"][-1] else it["outer"]
        inner, z0, z1 = it.get("inner"), it["z0"], it["z1"]
        n, b = len(outer), len(verts)
        if n < 3:
            continue
        verts += [(x, y, z0) for x, y in outer] + [(x, y, z1) for x, y in outer]
        if not inner:
            faces.append(tuple(range(b + n - 1, b - 1, -1)))
            faces.append(tuple(range(b + n, b + 2 * n)))
            faces += [(b + i, b + (i + 1) % n, b + n + (i + 1) % n, b + n + i) for i in range(n)]
            continue
        verts += [(x, y, z0) for x, y in inner] + [(x, y, z1) for x, y in inner]
        o0, o1, i0, i1 = b, b + n, b + 2 * n, b + 3 * n
        for i in range(n):
            j = (i + 1) % n
            faces += [(o1 + i, o1 + j, i1 + j, i1 + i), (o0 + i, i0 + i, i0 + j, o0 + j),
                      (o0 + i, o0 + j, o1 + j, o1 + i), (i0 + i, i1 + i, i1 + j, i0 + j)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.validate()
    me.materials.append(mat)
    obj = bpy.data.objects.new(name, me)
    col.objects.link(obj)
    obj.matrix_world = M
    return obj


def cylinders(name: str, items, col, mat, M: Matrix, seg: int = 16):
    """One mesh from many capped cylinders (PCB frame): {a: [x, y, z], b: [x, y, z], r}."""
    verts, faces = [], []
    for it in items:
        a, b, r = Vector(it["a"]), Vector(it["b"]), it["r"]
        axis = b - a
        if axis.length < 1e-6:
            continue
        w = axis.normalized()
        u = w.cross(Vector((0, 0, 1)) if abs(w.z) < 0.9 else Vector((1, 0, 0))).normalized()
        v = w.cross(u)
        base = len(verts)
        for end in (a, b):
            verts += [tuple(end + (u * math.cos(2 * math.pi * i / seg) + v * math.sin(2 * math.pi * i / seg)) * r)
                      for i in range(seg)]
        faces.append(tuple(range(base + seg - 1, base - 1, -1)))
        faces.append(tuple(range(base + seg, base + 2 * seg)))
        faces += [(base + i, base + (i + 1) % seg, base + seg + (i + 1) % seg, base + seg + i) for i in range(seg)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.validate()
    me.materials.append(mat)
    for poly in me.polygons:
        poly.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    col.objects.link(obj)
    obj.matrix_world = M
    return obj


def import_glb_pcb(path: str, col, mat, M: Matrix):
    """kicad-cli GLB (metres, PCB frame) -> one mesh in mm, tilted like the ghost."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = set(bpy.data.objects) - before
    meshes = [o for o in new if o.type == "MESH"]
    # the importer already honours the scene unit (1 unit = 1 mm); scale only if it arrived in metres
    span = max((o.matrix_world @ v.co).x for o in meshes for v in o.data.vertices) - \
        min((o.matrix_world @ v.co).x for o in meshes for v in o.data.vertices)
    k = 1000.0 if span < 10.0 else 1.0
    for o in meshes:
        o.data.transform(Matrix.Scale(k, 4) @ o.matrix_world)
        o.parent = None
        o.matrix_world = Matrix.Identity(4)
    for o in new - set(meshes):
        bpy.data.objects.remove(o)
    if len(meshes) > 1:
        with bpy.context.temp_override(active_object=meshes[0], selected_editable_objects=meshes):
            bpy.ops.object.join()
    obj = meshes[0]
    obj.name = "pcb_real"
    for c in obj.users_collection:
        c.objects.unlink(obj)
    col.objects.link(obj)
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    for poly in obj.data.polygons:
        poly.use_smooth = False
    obj.matrix_world = M
    return obj


def cut_below(obj, z: float, above: bool = False):
    """Remove everything of `obj` below height z (or above it with `above`): splits the floor off the case."""
    me = bpy.data.meshes.new("cutter")
    a, b = ((-500, -500, z), (500, 500, 500)) if above else ((-500, -500, -100), (500, 500, z))
    me.from_pydata([(x, y, w) for x in (a[0], b[0]) for y in (a[1], b[1]) for w in (a[2], b[2])], [],
                   [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    cutter = bpy.data.objects.new("cutter", me)
    bpy.context.scene.collection.objects.link(cutter)
    mod = obj.modifiers.new("no_floor", "BOOLEAN")
    mod.operation = "DIFFERENCE"
    mod.object = cutter
    for solver in ("MANIFOLD", "EXACT"):
        try:
            mod.solver = solver
            break
        except TypeError:
            continue
    dg = bpy.context.evaluated_depsgraph_get()
    new = bpy.data.meshes.new_from_object(obj.evaluated_get(dg))
    obj.modifiers.clear()
    import bmesh                            # the cut leaves long n-gons that shade black: triangulate them
    bm = bmesh.new()
    bm.from_mesh(new)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(new)
    bm.free()
    old, obj.data = obj.data, new
    bpy.data.meshes.remove(old)
    bpy.data.objects.remove(cutter)
    return obj


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scn = bpy.context.scene
    scn.unit_settings.system = "METRIC"
    scn.unit_settings.scale_length = 0.001      # 1 Blender unit = 1 mm
    scn.unit_settings.length_unit = "MILLIMETERS"
    return scn


def collection(name: str):
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    return col


def material(name: str, rgba, rough=0.55, alpha=1.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = rough
    if alpha < 1.0:
        bsdf.inputs["Alpha"].default_value = alpha
        mat.blend_method = "BLEND"
    return mat


def import_stl(path: str, name: str, col, mat):
    before = set(bpy.data.objects)
    if hasattr(bpy.ops.wm, "stl_import"):
        try:
            bpy.ops.wm.stl_import(filepath=path)
        except (RuntimeError, AttributeError):
            bpy.ops.import_mesh.stl(filepath=path)
    else:
        bpy.ops.import_mesh.stl(filepath=path)
    obj = (set(bpy.data.objects) - before).pop()
    obj.name = name
    for c in obj.users_collection:
        c.objects.unlink(obj)
    col.objects.link(obj)
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    for poly in obj.data.polygons:          # CAD meshes: flat shading, no smoothing artefacts
        poly.use_smooth = False
    return obj


def outline_curve(data: dict, col, tilt: float, z0: float):
    """PCB outline as a poly curve in the tilted PCB plane (reference / editing aid)."""
    pts = data["outline"]
    yf = data["features"]["front_y"]
    cu = bpy.data.curves.new("PCB_outline", "CURVE")
    cu.dimensions = "3D"
    sp = cu.splines.new("POLY")
    sp.points.add(len(pts) - 1)
    ct, st = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
    for p, (x, y) in zip(sp.points, pts):
        p.co = (x, yf + (y - yf) * ct, z0 + (y - yf) * st, 1.0)
    sp.use_cyclic_u = True
    obj = bpy.data.objects.new("PCB_outline", cu)
    col.objects.link(obj)
    return obj


def add_lights_and_camera(scn):
    world = bpy.data.worlds.new("World")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.93, 0.94, 0.96, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.7
    scn.world = world
    for name, loc, energy in (("Key", (-150, -250, 350), 4.0e6), ("Fill", (250, -50, 200), 1.6e6),
                              ("Rim", (0, 300, 250), 1.2e6), ("Under", (60, 0, -320), 2.0e6)):
        light = bpy.data.lights.new(name, "POINT")
        light.energy = energy
        light.shadow_soft_size = 60
        o = bpy.data.objects.new(name, light)
        o.location = loc
        scn.collection.objects.link(o)
    cam = bpy.data.cameras.new("Camera")
    cam.lens = 50
    cam.clip_start = 1
    cam.clip_end = 5000
    co = bpy.data.objects.new("Camera", cam)
    scn.collection.objects.link(co)
    scn.camera = co
    return co


def aim(cam_obj, loc, target):
    cam_obj.location = loc
    direction = Vector(target) - Vector(loc)
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def render(scn, cam, path, loc, target, res=(1600, 900), samples=24):
    aim(cam, loc, target)
    scn.render.engine = "CYCLES"
    scn.cycles.device = "CPU"
    scn.cycles.samples = samples
    try:
        scn.cycles.use_denoising = True
        scn.cycles.denoiser = "OPENIMAGEDENOISE"
    except (AttributeError, TypeError):
        scn.cycles.use_denoising = False
    scn.render.resolution_x, scn.render.resolution_y = res
    scn.render.film_transparent = False
    scn.render.filepath = path
    try:
        bpy.ops.render.render(write_still=True)
    except RuntimeError:          # denoiser not compiled in -> retry without it
        scn.cycles.use_denoising = False
        bpy.ops.render.render(write_still=True)


def main():
    a = parse_args()
    scn = reset_scene()
    data = json.load(open(os.path.join(ROOT, "data", "pcb_data.json")))
    p = scad_params()
    yf, z0 = data["features"]["front_y"], p["floor_t"] + p["front_clear"]
    M = frame_matrix(a.tilt, yf, z0)
    parts = collection("Print parts")
    ref = collection("Reference")
    m_left = material("PETG_left", (0.16, 0.18, 0.21, 1), 0.45)
    m_right = material("PETG_right", (0.23, 0.26, 0.30, 1), 0.45)
    m_pcb = material("PCB_ghost", (0.03, 0.20, 0.09, 1), 0.35)
    m_caps = material("Keycaps", (0.86, 0.86, 0.84, 1), 0.6)
    m_bat = material("Battery", (0.95, 0.55, 0.12, 1), 0.5)

    tag = f"{a.tilt:g}deg"
    left = import_stl(os.path.join(a.stl, f"chocofly_case_left_{tag}.stl"), "case_left", parts, m_left)
    right = import_stl(os.path.join(a.stl, f"chocofly_case_right_{tag}.stl"), "case_right", parts, m_right)
    ghost_path = os.path.join(a.stl, f"reference_pcb_ghost_{tag}.stl")
    ghost = import_stl(ghost_path, "pcb_ghost", ref, m_pcb) if os.path.exists(ghost_path) else None
    caps_path = os.path.join(a.stl, f"reference_keycaps_{tag}.stl")
    caps = import_stl(caps_path, "keycaps", ref, m_caps) if os.path.exists(caps_path) else None
    bat_path = os.path.join(a.stl, f"reference_battery_{tag}.stl")
    if os.path.exists(bat_path):
        import_stl(bat_path, "battery", ref, m_bat)
    outline_curve(data, ref, a.tilt, z0)

    # bottom covers: the floor (z < floor_t) as separate objects, so the inside can be shown by hiding them
    covers_col = collection("Bottom covers")
    m_cover = material("Bottom_cover", (0.30, 0.33, 0.38, 1), 0.5)
    covers = []
    for o, side in ((left, "left"), (right, "right")):
        cov = o.copy()
        cov.data = o.data.copy()
        cov.name = f"bottom_cover_{side}"
        covers_col.objects.link(cov)
        z_cut = p["floor_t"] + 0.01          # just above the floor top: a cut on that face leaves zero-thickness sheets
        cut_below(cov, z_cut, above=True)
        cut_below(o, z_cut)
        cov.data.materials.clear()
        cov.data.materials.append(m_cover)
        covers.append(cov)

    # real PCB: board body (green), component bodies (red), solder surfaces (grey), bumpers (blue)
    board, bumpers = [], None
    if os.path.exists(a.real_pcb) and os.path.exists(a.pcb_parts):
        real = collection("Real PCB")
        m_board = material("PCB_surface", (0.05, 0.38, 0.13, 1), 0.4)
        m_comp = material("Components", (0.80, 0.06, 0.05, 1), 0.45)
        m_cu = material("Solder_surfaces", (0.62, 0.63, 0.65, 1), 0.3)
        m_cu.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0.6
        m_bump = material("Bumpers", (0.20, 0.55, 0.95, 1), 0.6)
        sc = json.load(open(a.pcb_parts))
        t, cu = sc["pcb_t"], sc["cu_t"]
        pads = [dict(q, z0=t if q["side"] == "F" else -cu, z1=t + cu if q["side"] == "F" else 0.0)
                for q in sc["pads"]]
        board = [import_glb_pcb(a.real_pcb, real, m_board, M),
                 prisms("pcb_solder_surfaces", pads, real, m_cu, M),
                 prisms("pcb_components", sc["parts"], real, m_comp, M)]
        bumpers = prisms("pcb_bumpers", sc["bumpers"]["items"], real, m_bump, M)
        if sc.get("diodes"):                        # THT diodes as soldered (glass body, cathode band, leads)
            m_glass = material("Diode_glass", (0.85, 0.22, 0.06, 1), 0.15)
            m_band = material("Diode_band", (0.02, 0.02, 0.02, 1), 0.4)
            m_lead = material("Diode_leads", (0.75, 0.76, 0.78, 1), 0.25)
            m_lead.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 1.0
            for nm, mt in (("diode_body", m_glass), ("diode_band", m_band), ("diode_lead", m_lead)):
                board.append(cylinders("pcb_" + nm + "s", [c for c in sc["diodes"] if c["name"] == nm], real, mt, M))
        if ghost:                                   # the simple ghost stays for comparison, hidden
            ghost.hide_render = ghost.hide_viewport = True
            g = [ghost.matrix_world @ v.co for v in ghost.data.vertices]
            r = [board[0].matrix_world @ v.co for v in board[0].data.vertices]
            dx = max(abs(min(v.x for v in g) - min(v.x for v in r)), abs(max(v.x for v in g) - max(v.x for v in r)))
            dy = max(abs(min(v.y for v in g) - min(v.y for v in r)), abs(max(v.y for v in g) - max(v.y for v in r)))
            print(f"ALIGN real PCB vs ghost: max |dx| = {dx:.3f} mm, max |dy| = {dy:.3f} mm, "
                  f"real z {min(v.z for v in r):.2f}..{max(v.z for v in r):.2f} mm")
        print(f"REAL PCB pads={len(pads)} parts={len(sc['parts'])} bumpers={len(sc['bumpers']['items'])}")
        ghost = None                                # the real board replaces the ghost in renders
    else:
        print("REAL PCB skipped: run tools/fetch_chocofly.sh, kicad-cli export and tools/pcb_showcase.py")

    scn["tilt_deg"] = a.tilt
    scn["source"] = "Generated from scad/chocofly_case.scad — edit parameters there and re-run this script"
    scn["kicad_source"] = data["source"]

    cam = add_lights_and_camera(scn)
    top_side = [o for o in (ghost, caps, *board) if o]
    target = (0, 45, 5)
    if a.render:
        os.makedirs(a.render, exist_ok=True)
        # 1) empty case from the front-left, PCB hidden (bumpers stay: they show the touch points)
        for o in top_side:
            o.hide_render = True
        render(scn, cam, os.path.join(a.render, f"render_case_{tag}.png"), (-170, -300, 260), target,
               samples=a.samples)
        # 2) side view to show the tilt
        render(scn, cam, os.path.join(a.render, f"render_side_{tag}.png"), (-420, 45, 30), (0, 45, 12),
               res=(1600, 700), samples=a.samples)
        # 3) underside: desk-feet recesses, clip floor slits, dovetail seam
        render(scn, cam, os.path.join(a.render, f"render_bottom_{tag}.png"), (40, -140, -520), target,
               res=(1600, 900), samples=a.samples)
        # 4) assembled with the PCB (real board when available)
        for o in top_side:
            o.hide_render = False
        render(scn, cam, os.path.join(a.render, f"render_assembled_{tag}.png"), (-170, -300, 260),
               (0, 45, 8), samples=a.samples)
        if board and caps:
            # 5) real PCB top side without keycaps: switches, nice!nano, solder surfaces
            caps.hide_render = True
            render(scn, cam, os.path.join(a.render, f"render_pcb_top_{tag}.png"), (-120, -260, 300),
                   (0, 45, 8), samples=a.samples)
            caps.hide_render = False
    aim(cam, (-170, -300, 260), target)
    bpy.ops.wm.save_as_mainfile(filepath=a.out, compress=True)
    print("saved", a.out)

    # showcase: same scene, bottom covers hidden, so the bumpers and the PCB underside show from below
    if a.showcase_out:
        bpy.context.view_layer.layer_collection.children[covers_col.name].hide_viewport = True
        covers_col.hide_render = True
        scn["showcase"] = "Bottom covers hidden (collection 'Bottom covers') to show the bumper touch points from below"
        if a.render:
            render(scn, cam, os.path.join(a.render, f"render_showcase_below_{tag}.png"), (-60, -200, -330),
                   target, samples=a.samples)
            render(scn, cam, os.path.join(a.render, f"render_showcase_detail_{tag}.png"), (-175, -40, -60),
                   (-95, 55, 4), samples=a.samples)
        aim(cam, (-60, -200, -330), target)
        bpy.ops.wm.save_as_mainfile(filepath=a.showcase_out, compress=True)
        print("saved", a.showcase_out)


if __name__ == "__main__":
    main()
