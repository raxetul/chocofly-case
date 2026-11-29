"""Integration tests — the printed halves assembled with the (virtual) Chocofly PCB (IT-01..IT-23)."""
from __future__ import annotations

import numpy as np
import pytest
import trimesh
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

from conftest import boolean_volume, bumper_probe, bumper_shape, bumpers, extrude


def test_it01_halves_do_not_overlap(left, right):
    assert boolean_volume(left, right) < 0.01


def test_it02_seam_is_closed_but_not_fused(left, right, params):
    """Right half starts tab_clear past the seam; the dovetails bridge it."""
    assert right.bounds[0][0] == pytest.approx(params["tab_clear"], abs=0.02)
    assert left.bounds[1][0] == pytest.approx(params["tab_depth"], abs=0.05)
    probe = np.array([[params["tab_clear"] / 2, y, params["floor_t"] / 2] for y in np.linspace(-20, 0, 9)])
    assert not left.contains(probe).any() and not right.contains(probe).any()


def test_it03_pcb_fits_without_interference(case, pcb_solid):
    assert boolean_volume(case, pcb_solid) < 0.05


@pytest.mark.parametrize("name", ["socket", "diode", "shaft", "mcu_pins", "encoder", "misc_pins"])
def test_it04_underside_parts_clear_the_case(case, parts_envelope, name):
    assert boolean_volume(case, parts_envelope[name]) < 0.05


def _clip_axes(c):
    return np.array([c["x"], c["y"]]), np.array([c["tx"], c["ty"]]), np.array([c["nx"], c["ny"]])


def test_it05_lips_hold_the_pcb_down(case, data, params, frame):
    """Material right above the PCB top face at every clip; none inside the board."""
    for c in data["clips"]:
        p, t, n = _clip_axes(c)
        q = p + n * params["lip_overlap"] / 2
        above = frame.to_desk(q[0], q[1], params["pcb_t"] + params["lip_clear"] + params["lip_t"] / 3)
        inside_pcb = frame.to_desk(q[0], q[1], params["pcb_t"] / 2)
        assert case.contains([above])[0], c["name"]
        assert not case.contains([inside_pcb])[0], c["name"]


def test_it06_clip_beams_are_free_to_flex(case, data, params, frame):
    """Floor slit under each beam, the beam recess (beam = clip_beam_t) and the tip slit are open."""
    for c in data["clips"]:
        p, t, n = _clip_axes(c)
        d = frame.to_desk(p[0], p[1], 0)
        td = np.array([t[0], t[1] * frame.ct]); td /= np.linalg.norm(td)
        nd = np.array([n[0], n[1] * frame.ct]); nd -= nd.dot(td) * td; nd /= np.linalg.norm(nd)
        v_in = -(params["wall_gap"] + params["pcb_t"] * frame.st * max(0.0, n[1]))
        probes = []
        for u in np.linspace(0, params["clip_len"] - params["clip_lip_w"], 5):          # floor slit
            xy = d[:2] + td * u + nd * (v_in - (params["wall_t"] - params["clip_beam_t"]) + params["slit_w"] / 2 - 0.05)
            probes.append([xy[0], xy[1], params["floor_t"] / 2])
            # beam recess: open between the beam face and the old inner face, below the PCB
            xy = d[:2] + td * u + nd * (v_in - (params["wall_t"] - params["clip_beam_t"]) / 2)
            probes.append([xy[0], xy[1], params["floor_t"] + 0.5])
        u_tip = -params["clip_lip_w"] / 2 - 0.1 - params["clip_tip_ext"] - params["slit_w"] / 2                   # tip slit
        xy = d[:2] + td * u_tip + nd * (v_in - params["wall_t"] / 2)
        probes.append([xy[0], xy[1], 1.0])
        assert not case.contains(np.array(probes)).any(), c["name"]


def test_it07_bumper_pads_sit_one_bumper_below_the_pcb(case, data, params, frame):
    """Vertical probe from just under the PCB hits the pad top at rib_gap (+ drop over a part) below the PCB."""
    r_b = params["pcb_bumper_d"] / 2
    bs = bumpers(data)
    spots = [bumper_probe(b, r_b) for b in bs]
    origins, dirs = [], []
    for x, y in spots:
        origins.append(frame.to_desk(x, y, -0.05))
        dirs.append([0, 0, -1])
    locs, idx, _ = case.ray.intersects_location(np.array(origins), np.array(dirs), multiple_hits=False)
    assert len(idx) == len(spots)
    for loc, i in zip(locs, idx):
        x, y = spots[i]
        z_bottom = frame.to_desk(x, y, 0)[2]
        gap_vertical = z_bottom - loc[2]
        assert gap_vertical * frame.ct == pytest.approx(params["rib_gap"] + bs[i][3], abs=0.08), spots[i]


def test_it08_battery_fits_under_the_mcu(case, pcb_solid, parts_envelope, params, data, frame):
    bx, by, bt = params["battery"]
    notch_plan = frame.to_desk(0, data["features"]["notch_bottom_y"], 0)[1]
    back = notch_plan - params["wall_gap"] - params["battery_back_gap"] - params["battery_clear"]
    box = trimesh.creation.box(extents=[bx, by, bt])
    box.apply_translation([0, back - by / 2, params["floor_t"] - params["battery_pocket"] + bt / 2 + 0.01])
    assert boolean_volume(box, case) < 0.05
    assert boolean_volume(box, pcb_solid) < 0.05
    assert boolean_volume(box, parts_envelope["mcu_pins"]) < 0.05
    assert notch_plan - (back - by / 2) < 30          # "close to top centre"


def test_it09_usb_plug_relief(case, data, params, frame):
    """Wall at the notch bottom is lowered (parallel to the PCB) so a flush nice!nano's plug clears it."""
    yb = data["features"]["notch_bottom_y"]
    zp_cut = params["pcb_t"] - params["usb_relief_depth"]
    xs = np.linspace(-params["usb_relief_w"] / 2 + 1, params["usb_relief_w"] / 2 - 1, 8)   # skips the seam at x=0
    for x in xs:
        for dv in (0.3, 0.8, 1.3):                       # inside the wall thickness
            p = frame.to_desk(x, yb + params["wall_gap"] + dv, 0)
            z_cut = frame.plane_z(p[1], zp_cut)
            assert not case.contains([[p[0], p[1], z_cut + 0.3]])[0], (x, dv)
            assert case.contains([[p[0], p[1], z_cut - 0.5]])[0], (x, dv)     # wall still there below


def test_it10_walls_cover_the_pcb_edge(case, data, params, frame):
    """'Cover all edges': wall material beside the PCB edge over >= 90 % of the perimeter. The clip beams are
    skipped: their inner side is recessed to clip_beam_t on purpose."""
    ring = Polygon(data["outline"]).exterior
    u0 = -params["clip_lip_w"] / 2 - 0.1 - params["clip_tip_ext"] - params["slit_w"]
    ur = params["clip_len"] - params["clip_lip_w"] / 2
    spans = [LineString([(c["x"] + c["tx"] * u0, c["y"] + c["ty"] * u0),
                         (c["x"] + c["tx"] * ur, c["y"] + c["ty"] * ur)]).buffer(1.5) for c in data["clips"]]
    n_ok = n_all = 0
    for s in np.arange(0, ring.length, 2.0):
        p = ring.interpolate(s)
        if any(z.contains(p) for z in spans):
            continue
        q = ring.interpolate(s + 0.2)
        t = np.array([q.x - p.x, q.y - p.y]); t /= np.linalg.norm(t)
        nrm = np.array([t[1], -t[0]])                                       # outward for a CCW ring
        if not Polygon(data["outline"]).contains(affinity.translate(p, *(-nrm * 0.5))):
            nrm = -nrm
        v = params["wall_gap"] + 0.45 + params["pcb_t"] * frame.st
        probe = frame.to_desk(p.x + nrm[0] * v, p.y + nrm[1] * v, params["pcb_t"] / 2)
        n_all += 1
        n_ok += bool(case.contains([probe])[0])
    assert n_ok / n_all >= 0.90, f"{n_ok}/{n_all}"


def test_it11_pressed_keycaps_clear_the_case(case, data, params, frame):
    """Keycaps (16.8 mm) fully pressed (3 mm travel) must not touch walls or lips."""
    caps = []
    for x, y, rot in data["keys"]:
        sq = affinity.translate(affinity.rotate(Polygon([(-8.4, -8.4), (8.4, -8.4), (8.4, 8.4), (-8.4, 8.4)]),
                                                rot, origin=(0, 0)), x, y)
        caps.append(extrude(sq, params["pcb_t"] + 0.2, params["pcb_t"] + 6.2))
    m = trimesh.util.concatenate(caps)
    m.apply_transform(frame.matrix())
    assert boolean_volume(case, m) < 0.05


def test_it12_encoder_and_battery_budget_reported_by_scad(data, params, frame):
    """Clearances echoed by the SCAD file must be positive at this tilt."""
    enc_y = [e[1] for e in data["features"]["encoders"].values()]
    for y in enc_y:
        clear = frame.plane_z(frame.to_desk(0, y, 0)[1], -data["envelope"]["encoder"]) - params["floor_t"]
        assert clear > 0.5
    pin_front = min(p[1] for p in data["features"]["mcu_pins"]) - 1.3
    pins_z = frame.plane_z(frame.to_desk(0, pin_front, 0)[1], -data["envelope"]["mcu_pins"])
    assert pins_z - (params["floor_t"] + params["battery"][2]) > 0.5


# ------------------------------------------------------------------ negative controls
def test_it13_interference_check_detects_a_sunk_pcb(case, pcb_solid, params):
    """Control: the same check must FAIL if the PCB sits 1 mm lower (proves IT-03 is not vacuous)."""
    sunk = pcb_solid.copy()
    sunk.apply_translation([0, 0, -(params["rib_gap"] + 1.0)])
    assert boolean_volume(case, sunk) > 1.0


def test_it14_part_check_is_not_vacuous(case, parts_envelope, data, params, frame):
    """Control: sockets reaching 0.5 mm below the (lowered) rib tops must collide with the ribs."""
    deeper = params["rib_gap"] + params["rib_drop"] - data["envelope"]["socket"] + 0.5
    taller = parts_envelope["socket"].copy()
    taller.apply_translation([0, frame.st * deeper, -frame.ct * deeper])   # deeper along the PCB normal
    assert boolean_volume(case, taller) > 0.5


def test_it16_ribs_sit_rib_drop_below_the_pads(case, data, params, frame):
    """Between two bumpers the rib top is rib_gap + rib_drop below the PCB; the pads stay at rib_gap (IT-07)."""
    want = params["rib_gap"] + params["rib_drop"]
    n = 0
    for r in data["ribs"]:
        for a, b in zip(r["pads"], r["pads"][1:]):
            m = (np.add(a, b) / 2)
            u = np.subtract(r["p1"], r["p0"]); u = u / np.linalg.norm(u)
            nrm = np.array([-u[1], u[0]])
            c = np.array(r["p0"]) + u * float(np.subtract(m, r["p0"]) @ u)        # on the rib centre line
            if frame.to_desk(c[0], c[1], -want)[2] < params["floor_t"] + 0.5:
                continue                                                          # clamped at the floor
            o = frame.to_desk(c[0], c[1], -0.05)
            locs, _i, _ = case.ray.intersects_location([o], [[0, 0, -1]], multiple_hits=False)
            assert len(locs) == 1, r["name"]
            gap = (frame.to_desk(c[0], c[1], 0)[2] - locs[0][2]) * frame.ct
            assert gap == pytest.approx(want, abs=0.1), (r["name"], c.tolist(), gap)
            n += 1
    assert n >= 12


def test_it18_rib_legs_are_printed(case, data, params, frame):
    """At the middle of each leg segment the case has material at rib height (rib_gap + rib_drop under the PCB)."""
    want = params["rib_gap"] + params["rib_drop"]
    for g in data["rib_legs"]:
        for sg in g["segments"]:
            x, y = (sg[0] + sg[2]) / 2, (sg[1] + sg[3]) / 2
            o = frame.to_desk(x, y, -0.05)
            locs, _i, _ = case.ray.intersects_location([o], [[0, 0, -1]], multiple_hits=False)
            assert len(locs) == 1, (g["rib"], x, y)
            gap = (frame.to_desk(x, y, 0)[2] - locs[0][2]) * frame.ct
            assert gap == pytest.approx(want, abs=0.15), (g["rib"], x, y, gap)


def test_it17_wrist_locks_are_in_wall_dovetail_channels(case, data, params, frame):
    """Each lock: a dovetail channel inside the front wall (mouth narrower than the back: locks x/y), open
    through the floor, closed at the top wrist_rail_gap below the PCB, with round mouth lips, a housing wall
    behind it, and nothing outside the wall face."""
    m, b, depth = params["wrist_lock"]
    out = params["wall_gap"] + params["wall_t"]                         # outer wall face
    back = out - depth
    for x, y, ex, ey, nx, ny in data["wrist_locks"]:
        d = frame.to_desk(x, y, 0)
        e = np.array([ex, ey * frame.ct]); e /= np.linalg.norm(e)
        n = np.array([nx, ny * frame.ct]); n /= np.linalg.norm(n)
        top = frame.plane_z(d[1], -params["wrist_rail_gap"])              # channel top
        roof = frame.plane_z(d[1], -params["wrist_rail_gap"] + params["wrist_roof"] / 2)
        assert params["wrist_rail_gap"] >= 1.0
        def pt(u, v, z):
            q = d[:2] + e * u + n * v
            return [q[0], q[1], z]
        for z in (0.5, params["floor_t"] + 0.5, top - 0.9):        # the top follows the tilt: 0.9 margin at 8 deg
            probes = [pt(0, out - depth / 2, z),                       # channel centre: empty (floor open)
                      pt(b / 2 - 0.3, back + 0.3, z),                  # back corner (undercut): empty
                      pt(0, out - 0.2, z),                             # mouth in the wall face: empty
                      pt(m / 2 + 0.15, out - 0.1, z),                  # lip tip: rounded away
                      pt(m / 2 + 3, out + 1.5, z),           # outside the wall face: no boss
                      pt(m / 2 + 1.2, out - 0.5, z),                   # beside the mouth: solid (the lock)
                      pt(0, back - 0.7, z)]                            # housing wall behind: solid
            inside = case.contains(np.array(probes))
            assert list(inside) == [False] * 5 + [True, True], (x, y, z, list(inside))
        assert all(case.contains(np.array([pt(0, back + 0.5, roof), pt(0, out - 0.5, roof)]))), (x, y)  # closed top
        # click bump on each slanted face: solid just inside the face at bump height, open 1.5 mm higher
        r, h, zb = params["wrist_bump_r"], params["wrist_bump_h"], params["wrist_bump_z"]
        for sx in (-1, 1):
            p0, p1 = np.array([sx * b / 2, back]), np.array([sx * m / 2, out])
            dd = (p1 - p0) / np.linalg.norm(p1 - p0)
            nin = sx * np.array([-dd[1], dd[0]]) * (1 if dd[1] > 0 else -1)
            q = (p0 + p1) / 2 + nin * (h / 2)
            got = list(case.contains(np.array([pt(q[0], q[1], zb), pt(q[0], q[1], zb + r + 0.9)])))
            assert got == [True, False], (x, y, sx, got)
        # both housing ends run down to the floor as a concave curve (radius ~ housing height above the floor)
        r = top + params["wrist_rail_gap"] - params["wrist_roof"] - params["floor_t"]
        for s in (-1, 1):
            u = s * (params["wrist_boss_w"] / 2 + min(r, params["wrist_ramp_max"]) / 2)
            low, high = pt(u, back - 0.7, params["floor_t"] + 0.05 * r), pt(u, back - 0.7, params["floor_t"] + 0.5 * r)
            assert list(case.contains(np.array([low, high]))) == [True, False], (x, y, s)


def test_it20_outer_top_edge_is_rounded(case, data, params, frame):
    """All around the case the outer top edge of the wall has a top_round_r round: the sharp corner point is
    empty, a point on the round's inside is solid."""
    r = params["top_round_r"]
    out = params["wall_gap"] + params["wall_t"]
    ring = Polygon(data["outline"]).buffer(out, join_style=2).exterior
    clips = [Point(c["x"], c["y"]).buffer(14) for c in data["clips"]]
    n = 0
    for f in np.linspace(0, 1, 41)[:-1]:
        q = ring.interpolate(f, normalized=True)
        if any(z.contains(q) for z in clips) or abs(q.x) < 3:
            continue                                                  # clip heads and the split line
        c = Polygon(data["outline"]).buffer(out - 0.15, join_style=2).exterior
        p = c.interpolate(c.project(q))                                # 0.15 mm inside the outer face
        top = frame.plane_z(frame.to_desk(p.x, p.y, 0)[1], params["pcb_t"])
        d = frame.to_desk(p.x, p.y, 0)
        corner = [d[0], d[1], top - 0.15]
        inner = frame.to_desk(p.x, p.y, 0); inner = [inner[0], inner[1], top - r - 0.3]
        got = list(case.contains(np.array([corner, inner])))
        assert got == [False, True], (round(p.x, 1), round(p.y, 1), got)
        n += 1
    assert n >= 20


def test_it21_dust_shield_behind_each_clip_slit(case, data, params, frame):
    """Behind each tip slit a free half ring stands on the floor: its apex is solid (unless trimmed at a rib
    leg), the space inside it and the gap between its ends and the wall are empty."""
    r, t, gap = params["shield_r"], params["shield_t"], params["shield_gap"]
    uc = -params["clip_lip_w"] / 2 - 0.1 - params["clip_tip_ext"] - params["slit_w"] / 2
    legs = unary_union([LineString([s[:2], s[2:]]).buffer(params["rib_w"] / 2 + gap + 0.3)
                        for g in data["rib_legs"] for s in g["segments"]])
    n_apex = 0
    for c in data["clips"]:
        d = frame.to_desk(c["x"], c["y"], 0)
        tp = np.array([c["tx"], c["ty"] * frame.ct]); tp /= np.linalg.norm(tp)
        npl = np.array([c["nx"], c["ny"] * frame.ct]); npl -= (npl @ tp) * tp; npl /= np.linalg.norm(npl)
        v_in = -(params["wall_gap"] + params["pcb_t"] * frame.st * max(0.0, c["ny"]))
        z = params["floor_t"] + 1.5
        def pt(u, v):
            q = d[:2] + tp * u + npl * v
            return [q[0], q[1], z]
        uv = {"apex": (uc, v_in + gap + r + t / 2), "inside": (uc, v_in + gap + r / 2),
              "gap-": (uc - r - t / 2, v_in + gap / 2), "gap+": (uc + r + t / 2, v_in + gap / 2)}
        def on_leg(u, v):                                            # PCB-frame position vs. the rib legs
            return legs.contains(Point(c["x"] + c["tx"] * u + c["nx"] * v, c["y"] + c["ty"] * u + c["ny"] * v))
        keep = {k: q for k, q in uv.items() if not on_leg(*q)}
        got = dict(zip(keep, case.contains(np.array([pt(*q) for q in keep.values()]))))
        for k, inside in got.items():
            assert inside == (k == "apex"), (c["name"], k, got)
        n_apex += "apex" in got
    assert n_apex >= 8


def test_it22_clip_heads_merge_smoothly_into_the_wall(case, data, params, frame):
    """12 clips (2 front, 3 back, 1 side per half). Each clip head is part of the wall top: flat in the middle,
    an S-curve down to the wall top on both sides, the same outer round as the wall, a round between the lip
    top and its snap slope, and the tip slit only where the wall top is plain again (its edges rounded)."""
    assert len(data["clips"]) == 12
    assert sum(":side:" in c["name"] for c in data["clips"]) == 2
    a, L = params["clip_flat"] / 2, params["clip_ramp_l"]
    assert params["clip_tip_ext"] == pytest.approx(a + L - params["clip_lip_w"] / 2 + 0.1)
    H = params["lip_clear"] + params["lip_t"]
    top = params["pcb_t"]
    ro = -(params["wall_gap"] + params["wall_t"])
    vm = ro + params["wall_t"] / 2                                       # mid wall
    u0 = -params["clip_lip_w"] / 2 - 0.1 - params["clip_tip_ext"] - params["slit_w"]
    for c in data["clips"]:
        def pt(u, v, zp):
            return frame.to_desk(c["x"] + c["tx"] * u + c["nx"] * v, c["y"] + c["ty"] * u + c["ny"] * v, zp)
        probes = {"head body": (pt(0, vm, top + H - 0.3), True),
                  "head outer corner (round)": (pt(0, ro + 0.1, top + H - 0.1), False)}
        # the lip/slope corner D lives in the tilted PCB frame; at steep tilts it can sit inside the vertical wall
        # head (front clips): only probe it where its plan position is in the air gap
        zd_ = top + H - 0.05
        d_plan = (-params["wall_gap"] + 0.1) - zd_ * frame.st * c["ny"]
        w_in = -(params["wall_gap"] + params["pcb_t"] * frame.st * max(0.0, c["ny"]))
        if d_plan > w_in + 0.05:
            probes.update({
                  # the lip/slope corner point D (v = -wall_gap + 0.1, z = T = top + H - 0.05), 0.015 mm under it:
                  # solid if the corner were sharp, empty with the round (the round lowers D by ~0.05 mm)
                  "lip-slope corner (round)": (pt(0, -params["wall_gap"] + 0.1, top + H - 0.05 - 0.015), False)})
        for sg in (-1, 1):                                               # S-curve middle: h = H / 2 - 0.025
            probes[f"ramp {sg} low"] = (pt(sg * (a + L / 2), vm, top + H / 2 - 0.3), True)
            probes[f"ramp {sg} high"] = (pt(sg * (a + L / 2), vm, top + H / 2 + 0.3), False)
            probes[f"past head {sg} (plain wall)"] = (pt(sg * (a + L + 0.1), vm, top + 0.1), False)
        probes["slit top edge (round)"] = (pt(u0 - 0.06, vm, top - 0.06), False)
        probes["beside slit, below round"] = (pt(u0 - 0.6, vm, top - 0.5), True)
        got = case.contains(np.array([q for q, _ in probes.values()]))
        bad = [k for (k, (_, want)), g in zip(probes.items(), got) if bool(g) != want]
        assert not bad, (c["name"], bad)


def test_it23_battery_floor_pocket(case, data, params, frame):
    """Inside the battery rim the floor is lowered by battery_pocket (open above, floor_t - pocket of floor
    left), also across the split line (the battery is centred on it)."""
    bay = Polygon(data["battery_bay"]).buffer(-(params["battery_rim_t"] / 2 + 0.3 + 1.0))
    ft, pk = params["floor_t"], params["battery_pocket"]
    n = 0
    for x, y in [(-15, 40), (15, 40), (-18, 62), (18, 62), (-30, 50), (30, 50)]:
        if not bay.contains(Point(x, y)):
            continue
        q = frame.to_desk(x, y, 0)
        got = list(case.contains(np.array([[q[0], q[1], ft - pk + 0.3], [q[0], q[1], ft - pk - 0.3]])))
        assert got == [False, True], (x, y, got)
        n += 1
    assert n >= 4


def test_it19_battery_rim_connects_the_supports(case, data, params, frame):
    """Midway between neighbouring bay supports (inside the PCB outline) the rim stands floor_t + battery_rim_h."""
    bay = data["battery_bay"]
    outline = Polygon(data["outline"])
    n = 0
    for a, b in zip(bay, bay[1:]):
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        if abs(mx) < 1.0 or not outline.buffer(-1.0).contains(Point(mx, my)):
            continue                                                  # split line / notch wall closes the bay
        o = frame.to_desk(mx, my, -params["rib_gap"])
        o[2] = params["floor_t"] + params["battery_rim_h"] + 0.5
        locs, _i, _ = case.ray.intersects_location([o], [[0, 0, -1]], multiple_hits=False)
        assert len(locs) == 1, (mx, my)
        assert locs[0][2] == pytest.approx(params["floor_t"] + params["battery_rim_h"], abs=0.05), (mx, my)
        n += 1
    assert n >= 4
