"""Unit tests — each module/rule in isolation.

UT-01..UT-05: KiCad import (needs the v3.0 board; skipped otherwise)
UT-06..UT-14: layout rules on the generated data (data/pcb_data.json)
"""
from __future__ import annotations

import json
import math
import os
import re
import zipfile

import numpy as np
import pytest
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

from conftest import GERBER_ZIP, PCB_PATH, PLA_SNAP_STRAIN, ROOT, bumper_shape, bumpers

needs_pcb = pytest.mark.skipif(not os.path.exists(PCB_PATH), reason="KiCad board not available (tools/fetch_chocofly.sh)")


# ------------------------------------------------------------------ KiCad import
def test_ut01_arc_sampling_passes_through_start_mid_end():
    from kicadlib.board import arc_points
    pts = arc_points((0, 0), (1, 1), (2, 0), seg_len=0.05)
    assert pts[0] == pytest.approx((0, 0), abs=1e-9)
    assert pts[-1] == pytest.approx((2, 0), abs=1e-9)
    assert min(math.dist(p, (1, 1)) for p in pts) < 0.03
    assert all(abs(math.dist(p, (1, 0)) - 1.0) < 1e-9 for p in pts)


def test_ut02_footprint_transform_roundtrip():
    from kicadlib.board import inverse_xform, xform
    at = (12.3, -45.6, 13.5)
    for p in [(0, 0), (5.5, 0), (-3.275, -5.95), (8.275, -3.75)]:
        assert inverse_xform(at, xform(at, p)) == pytest.approx(p, abs=1e-9)


@needs_pcb
def test_ut03_outline_matches_published_dimensions():
    """README of vlkv/chocofly: v3.0 PCB is 304 x 133.5 mm."""
    from kicadlib import board, outline
    b = board.load(PCB_PATH)
    loops = outline.chain(b.edge_polylines())
    xs = [p[0] for p in loops[0]]
    ys = [p[1] for p in loops[0]]
    assert max(xs) - min(xs) == pytest.approx(304.0, abs=0.05)
    assert max(ys) - min(ys) == pytest.approx(133.5, abs=0.05)


@needs_pcb
def test_ut04_footprint_transform_matches_manufactured_drill_file():
    """Every plated hole computed from the board file must sit on a hole of the fab drill file."""
    if not os.path.exists(GERBER_ZIP):
        pytest.skip("gerber zip not available")
    from kicadlib import board
    with zipfile.ZipFile(GERBER_ZIP) as z:
        name = next(n for n in z.namelist() if n.endswith("PTH.drl") and "NPTH" not in n and "MACOSX" not in n)
        drl = z.read(name).decode()
    holes = np.array([(float(m.group(1)), -float(m.group(2)))           # drill Y is up
                      for m in re.finditer(r"^X(-?[\d.]+)Y(-?[\d.]+)", drl, re.M)])
    b = board.load(PCB_PATH)
    pads = [p.pos for f in b.footprints for p in f.pads if p.kind == "thru_hole"]
    err = [np.hypot(*(holes - np.array(p)).T).min() for p in pads]
    assert len(pads) > 400
    assert max(err) < 0.01


@needs_pcb
def test_ut05_board_has_expected_parts():
    from kicadlib import board
    b = board.load(PCB_PATH)
    assert len(b.by_lib("Kailh")) == 60
    assert len(b.by_lib("diode")) == 62
    assert {f.ref for f in b.by_lib("EVQWGD001")} == {"ENC1", "ENC2"}
    assert b.fp("MCU1").lib == "ProMicro"


# ------------------------------------------------------------------ layout rules
def test_ut06_support_ribs_per_half(data):
    """Same number of ribs on both halves, as many as data/rib_layout.json defines (3)."""
    names = [r["name"] for r in data["ribs"]]
    n_left = sum(n.startswith("L:") for n in names)
    assert n_left == sum(n.startswith("R:") for n in names) == 3


def _short_ribs() -> set:
    """Ribs marked "short" in data/rib_layout.json (hand-placed, thumb side) are exempt from full length."""
    path = os.path.join(ROOT, "data", "rib_layout.json")
    if not os.path.exists(path):
        return set()
    with open(path, encoding="utf-8") as fh:
        return {r["name"] for r in json.load(fh)["ribs"] if r.get("short")}


def test_ut07_ribs_run_front_to_back(data):
    """Each rib runs front -> back and stays on the board; full-length ribs span > 65 mm."""
    outline = Polygon(data["outline"])
    short = _short_ribs()
    for r in data["ribs"]:
        line = LineString([r["p0"], r["p1"]])
        assert r["p1"][1] > r["p0"][1], r["name"]                      # front end first
        if r["name"] not in short:
            assert r["p1"][1] > r["p0"][1] + 60, r["name"]             # goes to the back
            assert line.length > 65, r["name"]
        assert outline.buffer(3.0).contains(line), r["name"]           # stays on the board


def test_ut08_rib_profiles_are_well_formed(data):
    for r in data["ribs"]:
        L = math.dist(r["p0"], r["p1"])
        prev = -1.0
        for s0, s1, h in r["profile"]:
            assert 0.0 <= s0 < s1 <= L + 5e-3          # values are rounded to 1 um
            assert s0 >= prev - 5e-3
            assert h > 0
            prev = s1


def test_ut09_pcb_bumper_spots_are_clear_of_parts(data, params):
    """Every bumper sits on empty PCB: no part, peg hole or solder joint under it (+ 0.5 mm).
    A PCB slot may run under a bumper (it bridges the slot) when it covers <= 25 % of the bumper."""
    import manual_ribs
    parts = manual_ribs.no_touch_from_data(data, slots=False)   # obstacles + switch peg holes
    slots = unary_union([Polygon(c).buffer(0) for c in data["cutouts"]])
    r = params["pcb_bumper_d"] / 2
    spots = bumpers(data)
    assert len(spots) >= 30
    for b in spots:
        shape = bumper_shape(b, r)
        assert parts.distance(shape) >= 0.5 - 1e-3, b
        assert slots.intersection(shape).area <= 0.25 * shape.area + 1e-6, b
        assert Polygon(data["outline"]).buffer(-0.5).contains(shape), b


def test_ut10_every_rib_carries_bumpers(data):
    short = _short_ribs()
    for r in data["ribs"]:
        assert len(r["pads"]) >= (2 if r["name"] in short else 3), r["name"]


def _spec() -> dict:
    with open(os.path.join(ROOT, "data", "rib_layout.json"), encoding="utf-8") as fh:
        return json.load(fh)


def test_ut22_rib_bumpers_sit_beside_the_diodes(data):
    """Per rib: one half bumper per key of its column, straight edge parallel to the column and diode_gap
    (+ 0.5) mm from the key's diode, round side away from it (a "D" seen from the bottom); the rib is
    parallel to the column. Along the column each bumper sits front_shift (- 0.2) mm to the front of the
    diode centre. Keys listed in skip_keys get no bumper."""
    import manual_ribs as mr
    spec = _spec()
    g, shift = spec["diode_gap"], spec["front_shift"]
    by = {r["name"]: r for r in data["ribs"]}
    for side in "LR":
        cols = mr.columns(data, side)
        for rs in spec["ribs"]:
            r = by[side + ":" + rs["name"].split(":", 1)[1]]
            keys = [k for i, k in enumerate(cols[rs["column"] - 1], 1) if i not in rs.get("skip_keys", [])]
            assert len(r["pads"]) == len(keys), r["name"]
            _c, n, t = mr.key_axes(keys[0])
            u = np.subtract(r["p1"], r["p0"]) / math.dist(r["p0"], r["p1"])
            assert abs(float(u @ n)) < 1e-3, r["name"]                       # rib parallel to the column
            for k, p, a in zip(keys, r["pads"], r["pad_angle"]):
                c, n, t = mr.key_axes(k)
                rn = np.array([math.cos(math.radians(a)), math.sin(math.radians(a))])
                assert float(rn @ n) == pytest.approx(-1.0, abs=1e-4), (r["name"], p)   # round side to local -x
                assert rn[0] < 0, (r["name"], p)                                       # "D" from the bottom
                dio = mr.own_diode(data, k)
                gap = mr.half_disc(p, a, 3.5).distance(dio)
                assert g - 1e-3 <= gap <= g + 0.5, (r["name"], p, gap)
                ahead = float(np.subtract(dio.centroid.coords[0], p) @ t)           # to the front of the diode
                assert ahead >= shift - 0.2, (r["name"], p, ahead)


def test_ut27_rib_legs_join_the_wall_past_the_clip_beams(data, params):
    """Every rib end pulled back from a snap clip has a leg: it starts at the rib end, ends in the wall, and
    stays clear of every clip beam + slits (0.3 mm pad), so the clips can still flex."""
    import case_design as cd
    trimmed = [r for r in data["ribs"] if "p1" in r.get("trimmed", [])]
    legs = {g["rib"]: g for g in data["rib_legs"]}
    assert trimmed and sorted(r["name"] for r in trimmed) == sorted(legs)
    outline = Polygon(data["outline"])
    beams = [cd.clip_beam_zone(cd.Clip(**c), pad=0.3) for c in data["clips"]]
    w = params["rib_w"] / 2
    wall = outline.buffer(params["wall_gap"] + params["wall_t"]).difference(outline.buffer(params["wall_gap"]))
    for r in trimmed:
        g = legs[r["name"]]
        segs = [LineString([s[:2], s[2:]]) for s in g["segments"]]
        assert Point(segs[0].coords[0]).distance(Point(r["p1"])) <= w + 1e-3, r["name"]   # starts at the rib end
        assert wall.contains(Point(segs[-1].coords[-1])), r["name"]                       # ends in the wall
        body = unary_union([sg.buffer(w, cap_style=2) for sg in segs])
        assert all(not z.intersects(body) for z in beams), r["name"]


def test_ut25_risers_sit_beside_the_diodes(data):
    """Central risers (no rib): straight edge parallel to the nearest key column, diode_gap (+ 0.5) mm from that
    key's diode, round side away from it; the right riser is the exact mirror of the left one."""
    import manual_ribs as mr
    spec = _spec()
    g = spec["diode_gap"]
    n_r = 2 * len(spec["risers"])
    pts, angs = data["risers"][:n_r], data["riser_angle"][:n_r]
    left = [(p, a) for p, a in zip(pts, angs) if p[0] < 0]
    assert len(left) == len(spec["risers"])
    for p, a in left:
        k = min((k for k in data["keys"] if k[0] < 0), key=lambda k: math.dist(mr.key_axes(k)[0], p))
        c, n, _t = mr.key_axes(k)
        rn = np.array([math.cos(math.radians(a)), math.sin(math.radians(a))])
        assert abs(float(rn @ n)) == pytest.approx(1.0, abs=1e-4), p               # parallel to the column
        dio = mr.own_diode(data, k)
        assert float(rn @ np.subtract(p, dio.centroid.coords[0])) > 0, p          # round side away from it
        gap = mr.half_disc(p, a, 3.5).distance(dio)
        assert g - 1e-3 <= gap <= g + 0.5, (p, gap)


def test_ut26_wrist_locks_on_the_front_edge(data, params, frame):
    """>= 2 wrist-rest locks per half, on the slanted front edge, mirrored, housing with its two end ramps
    (+ 1 mm) clear of the snap clips, and no PCB part above the housing (it reaches under the PCB edge)."""
    import case_design as cd
    ws = data["wrist_locks"]
    w = params["wrist_boss_w"]
    assert sum(q[0] < 0 for q in ws) >= 2 and sum(q[0] > 0 for q in ws) >= 2
    edge = Polygon(data["outline"]).exterior
    beams = [cd.clip_beam_zone(cd.Clip(**c), pad=0.0) for c in data["clips"]]
    pts = sorted((round(q[0], 2), round(q[1], 2)) for q in ws)
    assert sorted((round(-x, 2), y) for x, y in pts) == pts
    for x, y, ex, ey, nx, ny in ws:
        assert edge.distance(Point(x, y)) < 0.01, (x, y)
        assert y < data["features"]["front_y"] + 60, (x, y)                  # front edge
        assert not Polygon(data["outline"]).contains(Point(x + nx, y + ny)), (x, y)   # n points outward
        top = frame.plane_z(frame.to_desk(x, y, 0)[1], params["wrist_roof"] - params["wrist_rail_gap"])
        half = w / 2 + min(top - params["floor_t"] + 0.6, params["wrist_ramp_max"])   # core + ramp
        boss = LineString([(x - ex * half, y - ey * half), (x + ex * half, y + ey * half)]).buffer(1.0)
        assert all(not z.intersects(boss) for z in beams), (x, y)
        reach = params["wrist_lock"][2] + params["wrist_back"] - params["wall_gap"] - params["wall_t"]
        house = Polygon([(x + ex * u + nx * v, y + ey * u + ny * v)
                         for u, v in ((-half, -reach), (half, -reach), (half, 0), (-half, 0))])
        for o in data["obstacles"].values():
            assert not any(Polygon(p).buffer(0).intersects(house) for p in o["polys"]), (x, y)


def test_ut29_slit_shields_clear_of_parts(data, params):
    """The dust shield behind each clip tip slit (a half ring, outer radius shield_r + shield_t) has no PCB
    part above it."""
    ro = params["shield_r"] + params["shield_t"]
    uc = -params["clip_lip_w"] / 2 - 0.1 - params["clip_tip_ext"] - params["slit_w"] / 2
    for c in data["clips"]:
        t, n = np.array([c["tx"], c["ty"]]), np.array([c["nx"], c["ny"]])
        cen = np.array([c["x"], c["y"]]) + t * uc + n * (params["shield_gap"] - params["wall_gap"])
        ring = Point(*cen).buffer(ro)
        for o in data["obstacles"].values():
            assert not any(Polygon(p).buffer(0).intersects(ring) for p in o["polys"]), c["name"]


def test_ut28_battery_bay_joins_the_central_supports(data):
    """The bay rim runs through the 2 front full posts and the 4 central risers (left front -> right front),
    is symmetric, and contains the whole MCU pin field."""
    bay = data["battery_bay"]
    assert len(bay) == 6
    posts = {(round(x, 3), round(y, 3)) for x, y in data["center_posts"] if abs(x) > 1e-6}
    n_r = 2 * len(_spec()["risers"])
    risers = {(round(x, 3), round(y, 3)) for x, y in data["risers"][:n_r]}
    assert {(round(x, 3), round(y, 3)) for x, y in bay} == posts | risers
    assert sorted((round(-x, 3), round(y, 3)) for x, y in bay) == sorted((round(x, 3), round(y, 3)) for x, y in bay)
    poly = Polygon(bay)
    assert poly.is_valid and poly.area > 2500                                 # mm^2; the old bay was ~1100
    pins = [p for p in data["features"]["mcu_pins"] if p[1] < max(y for _x, y in bay)]
    assert all(poly.contains(Point(p)) for p in pins)


def test_ut23_risers_and_posts_are_symmetric(data):
    """Risers, side/edge pads and full posts: the right half is the exact mirror of the left (mirrored half
    discs: angles sum to 180). Ribs: same count and column on both halves."""
    names = [r["name"] for r in data["ribs"]]
    assert sorted(n[2:] for n in names if n[0] == "L") == sorted(n[2:] for n in names if n[0] == "R")
    for key in ("center_posts", "risers"):
        pts = sorted((round(x, 3), round(y, 3)) for x, y in data[key])
        assert sorted((round(-x, 3), y) for x, y in pts) == pts, key
    ang = {(round(x, 3), round(y, 3)): a for (x, y), a in zip(data["risers"], data["riser_angle"])}
    for (x, y), a in ang.items():
        assert (a + ang[(round(-x, 3), y)]) % 360 == pytest.approx(180, abs=0.01), (x, y)   # mirrored half disc
    assert all(a is None for a in data["center_post_angle"])                 # full round posts


def test_ut24_bumper_on_a_part_has_a_lowered_pad(data, params):
    """A bumper over a part must rest on it: its pad drop equals the tallest part under the bumper."""
    r = params["pcb_bumper_d"] / 2
    obs = {k: unary_union([Polygon(p).buffer(0) for p in o["polys"]]) for k, o in data["obstacles"].items()}
    for b in bumpers(data):
        shape = bumper_shape(b, r)
        tallest = max([data["obstacles"][k]["height"] for k, g in obs.items() if g.intersects(shape)], default=0.0)
        assert b[3] == pytest.approx(tallest, abs=1e-6), b


def test_ut11_hug_points_count_and_distribution(data):
    """Spec: >= 4 clips on the bottom edge (2 per side) and >= 6 on the top edge."""
    clips = data["clips"]
    front = [c for c in clips if ":front:" in c["name"]]
    top = [c for c in clips if ":top_" in c["name"]]
    assert len(front) >= 4 and len(top) >= 6
    assert sum(c["x"] < 0 for c in front) >= 2 and sum(c["x"] > 0 for c in front) >= 2
    assert sum(c["x"] < 0 for c in top) >= 3 and sum(c["x"] > 0 for c in top) >= 3


def test_ut12_clip_lips_clear_keycaps(data, params):
    """Lip footprint must stay out of every keycap cell (17.5 mm Chosfox spacing)."""
    from shapely import affinity
    cells = []
    for x, y, rot in data["keys"]:
        sq = Polygon([(-8.75, -8.75), (8.75, -8.75), (8.75, 8.75), (-8.75, 8.75)])
        cells.append(affinity.translate(affinity.rotate(sq, rot, origin=(0, 0)), x, y))
    caps = unary_union(cells)
    h = params["clip_lip_w"] / 2
    for c in data["clips"]:
        p, t, n = np.array([c["x"], c["y"]]), np.array([c["tx"], c["ty"]]), np.array([c["nx"], c["ny"]])
        lip = Polygon([p - t * h, p + t * h, p + t * h + n * params["lip_overlap"], p - t * h + n * params["lip_overlap"]])
        assert lip.distance(caps) >= 0.5, c["name"]


def test_ut13_clip_strain_within_pla_limit(params):
    """Horizontal cantilever: eps = 1.5 * t * delta / L^2 (PCB edge must pass the lip)."""
    t = params["clip_beam_t"]                          # the beam is recessed from the 2.4 mm wall
    delta = params["wall_gap"] + params["lip_overlap"]
    L = params["clip_len"] - params["clip_lip_w"] / 2
    eps = 1.5 * t * delta / L ** 2
    assert eps <= PLA_SNAP_STRAIN, f"strain {eps:.3%}"


def test_ut14_desk_feet_inside_footprint_and_spread(data):
    outline = Polygon(data["outline"])
    feet = [Point(p) for p in data["desk_bumpers"]]
    assert len(feet) >= 8
    assert all(outline.buffer(-4).contains(f) for f in feet)
    xs = [f.x for f in feet]
    ys = [f.y for f in feet]
    assert min(xs) < -140 and max(xs) > 140            # supports the pinky ends
    assert min(ys) < -10 and max(ys) > 100             # supports front and back
