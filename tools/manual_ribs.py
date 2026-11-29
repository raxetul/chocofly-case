#!/usr/bin/env python3
"""Apply the hand-placed support layout (data/rib_layout.json) to data/pcb_data.json + scad/chocofly_pcb_data.scad.

Runs from data/pcb_data.json (outline, cutouts, obstacles, keys). When the KiCad file is present, the
bottom-side solder surfaces are added to the keep-out as well.

Angles are top-view directions of a half bumper's round side. Seen from the bottom x flips, so a round
side to -x reads as "D" and a round side to +x as a reverse "D".

Rib bumpers ("ribs": one entry per left rib, `column` = key column counted from the outer edge):
  * one half bumper (a Ø7 x 2 mm bumper cut in two) per key of the column, on BOTH halves;
  * straight edge parallel to the key column, `diode_gap` mm from the key's diode (the diode on the
    key's +x side), round side away from the diode -> a "D" seen from the bottom on both halves;
  * the same key-local s for every key of the column, so the bumpers line up; along the column each
    bumper sits `front_shift` mm to the front of the diode centre, or as far to the front as the parts allow
    (socket = the real Z-shaped body, not a box); the rib runs through them parallel to the column. Right ribs follow the right diodes (footprints are not mirrored), so
    they are not exact x-mirrors of the left ribs;
  * keep-out: parts, solder surfaces, switch peg holes (+ bumper_margin). A PCB slot may run under a
    bumper (the bumper bridges it) when it covers at most `slot_overlap_max` of the bumper area.
  * `skip_keys` (1 = front key): keys of the column that get no bumper (both halves).
  * a rib end pulled back from a snap clip gets a leg to the wall just past the clip's flex beam
    (diagonal 3 mm inside the edge, then straight into the wall).
risers [x, y]: no rib. Half bumper beside the nearest key's diode: straight edge parallel to that key's column,
  `diode_gap` from the diode, round side away from it. The right riser is the exact mirror of the left one.
wrist_locks {fractions, boss_w}: vertical dovetail channels in bosses on the outer front wall (wrist rest
  slides down from above, locked in x/y), at `fractions` of each half's slanted front edge (from the centre
  end), mirrored; a boss (+ 2 mm) never touches a snap clip.
battery bay: rim through the 2 front full posts and the 4 central risers (data "battery_bay").
full_posts [x, y]: full Ø7 bumpers, exact mirror pair; x = 0 gives one post split between the halves.
side_pads [x, y] / edge_pads [x, y, angle]: half bumpers at exact positions (checked, not moved), mirrored.

    python3 tools/manual_ribs.py [--layout data/rib_layout.json]
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys

import numpy as np
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import case_design as cd          # noqa: E402
import extract_pcb as ep          # noqa: E402

PEG_HOLES = ((0.0, 5.9), (-5.0, 3.8))   # switch peg holes, footprint-local (same as case_design)
PEG_R = 1.2
PCB_FILE = os.path.join(ROOT, "vendor", "chocofly", "pcb", "chocofly.kicad_pcb")
BUMPER = {"d": 7.0, "h": 2.0, "margin": 0.5}   # Ø7 x 2 mm bumper; margin to anything on the PCB


# ------------------------------------------------------------------ geometry helpers
def key_to_top(key, pt):
    """Footprint-local point -> top-view board point. KEYS store (x, top-view y, rotation)."""
    x0, y_top, deg = key
    t = math.radians(deg)
    x, y = pt
    bx = x0 + x * math.cos(t) + y * math.sin(t)
    by = -y_top - x * math.sin(t) + y * math.cos(t)
    return bx, -by


def key_axes(key):
    """Key centre, local +x (column normal) and local +y (column axis, to the back) in the top view."""
    r = math.radians(key[2])
    return (np.array(key_to_top(key, (0.0, 0.0))), np.array([math.cos(r), math.sin(r)]),
            np.array([-math.sin(r), math.cos(r)]))


def half_disc(center, angle_deg: float, r: float) -> Polygon:
    """Half disc, straight edge through `center`, round side towards `angle_deg`."""
    a0 = math.radians(angle_deg)
    pts = [(center[0] + r * math.cos(a0 + t), center[1] + r * math.sin(a0 + t))
           for t in np.linspace(-math.pi / 2, math.pi / 2, 33)]
    return Polygon(pts)


def disc(center, r: float) -> Polygon:
    return Point(center).buffer(r, 64)


def mirror(p):
    return [round(-p[0], 3), p[1]]


def mirror_angle(a: float) -> float:
    return round((180.0 - a) % 360.0, 2)


# ------------------------------------------------------------------ keep-out
def solder_surfaces_bottom() -> list:
    """Bottom-side exposed copper from the KiCad file (empty list when the file is missing)."""
    if not os.path.exists(PCB_FILE):
        print("note: KiCad file missing - solder surfaces not added to the keep-out")
        return []
    import pcb_showcase as ps
    from kicadlib import sexpr
    with open(PCB_FILE, encoding="utf-8") as fh:
        tree = sexpr.parse(fh.read())
    return [Polygon(q["outer"]).buffer(0) for q in ps.pads(tree) if q["side"] == "B"]


def no_touch_from_data(d: dict, extra=(), slots: bool = True):
    """Keep-out: parts + switch peg holes (+ PCB slots when `slots`) (+ `extra`, e.g. solder surfaces)."""
    holes = [Point(key_to_top(k, q)).buffer(PEG_R) for k in d["keys"] for q in PEG_HOLES]
    geo = [Polygon(p).buffer(0) for o in d["obstacles"].values() for p in o["polys"]] + holes + list(extra)
    if slots:
        geo += [Polygon(c).buffer(0) for c in d["cutouts"]]
    return unary_union(geo)


# ------------------------------------------------------------------ columns and diodes
def columns(d: dict, side: str) -> list:
    """Main key columns of one half, outer column first; each column = keys sorted front -> back."""
    groups = {}
    for k in d["keys"]:
        if (k[0] < 0) != (side == "L") or not 9.0 <= abs(k[2]) <= 14.0:
            continue
        c, n, _ = key_axes(k)
        groups.setdefault((k[2], round(float(c @ n) / 9.0)), []).append(k)
    cols = [sorted(v, key=lambda k: key_axes(k)[0] @ key_axes(k)[2]) for v in groups.values() if len(v) >= 4]
    return sorted(cols, key=lambda v: -abs(np.mean([key_axes(k)[0][0] for k in v])))


def own_diode(d: dict, key) -> Polygon:
    """The diode on the key's +x side (the one the bumper sits beside)."""
    c, n, _ = key_axes(key)
    polys = [Polygon(p).buffer(0) for p in d["obstacles"]["diode"]["polys"] if len(p) > 2]
    cand = [p for p in polys if (np.array(p.centroid.coords[0]) - c) @ n > 2.0]
    return min(cand, key=lambda p: p.centroid.distance(Point(c)))


def column_bumpers(d, keys, parts, slots, inside, gap: float, slot_max: float, shift: float):
    """Straight edge `gap` from the diode (same s for the whole column), round side to -x (local).

    Along the column every bumper sits `shift` mm to the front of the diode centre, or as far to the front
    as the parts allow (per key: the rib line does not depend on t). Returns (centres, angles, clearances,
    local (s, [t per key])); s = straight edge offset along local +x, t along local +y (to the back).
    """
    r, margin = BUMPER["d"] / 2, BUMPER["margin"]
    frames = [key_axes(k) for k in keys]
    diodes = [own_diode(d, k) for k in keys]
    s_face = min(min((np.array(q) - c) @ n for q in dd.exterior.coords) for (c, n, _), dd in zip(frames, diodes))
    t_mid = float(np.mean([(np.array(dd.centroid.coords[0]) - c) @ t for (c, _n, t), dd in zip(frames, diodes)]))

    def fit(c, n, t, s):
        ang = math.degrees(math.atan2(-n[1], -n[0]))
        for tt in np.arange(t_mid - shift, t_mid + 3.0, 0.05):       # front first, back towards the diode
            p = c + n * s + t * tt
            h = half_disc(p, ang, r)
            if not inside.contains(h) or slots.intersection(h).area > slot_max * h.area:
                continue
            clear = parts.distance(h)
            if clear >= margin:
                return p, ang, clear, tt
        return None

    for s in np.arange(s_face - gap, s_face - gap - 3.0, -0.05):
        got = [fit(c, n, t, s) for c, n, t in frames]
        if all(got):
            return ([(round(float(p[0]), 3), round(float(p[1]), 3)) for p, _, _, _ in got],
                    [round(a, 2) for _, a, _, _ in got], [round(float(c), 3) for _, _, c, _ in got],
                    (round(float(s), 2), [round(float(tt), 2) for *_, tt in got]))
    raise SystemExit(f"column at {np.round(frames[0][0], 1)}: no spot for a half Ø{BUMPER['d']:g} bumper beside the diodes")


def place_end(c, u, s, sign, outline, ext):
    """Keep an end inside the board as drawn; an end at/over the edge goes `ext` into the wall."""
    p = c + u * s
    if outline.contains(Point(p)) and outline.exterior.distance(Point(p)) > 1.0:
        return p, False
    ln = LineString([c, c + u * sign * 300]).intersection(outline)
    piece = ln if ln.geom_type == "LineString" else min(ln.geoms, key=lambda g: g.distance(Point(c)))
    edge = max(piece.coords, key=lambda q: sign * np.dot(np.subtract(q, c), u))
    return np.array(edge) + u * sign * ext, True


def rib_notches(p0, p1, d, lay) -> list:
    """Intervals where the rib passes under a part: [x0, y0, x1, y1, part height]."""
    line = LineString([p0, p1])
    out = []
    for _k, o in d["obstacles"].items():
        g = unary_union([Polygon(p).buffer(0) for p in o["polys"]])
        hit = line.intersection(g.buffer(lay.rib_w / 2 + lay.rib_air))
        for seg in getattr(hit, "geoms", [hit]):
            if seg.is_empty or seg.length < 1e-6:
                continue
            (ax, ay), (bx, by) = seg.coords[0], seg.coords[-1]
            out.append((round(ax, 3), round(ay, 3), round(bx, 3), round(by, 3), round(o["height"], 3)))
    return out


def part_drop(shape, d) -> float:
    """Height of the tallest part under a bumper (0 = bare PCB): the pad drops by this much."""
    h = 0.0
    for o in d["obstacles"].values():
        if any(Polygon(p).buffer(0).intersects(shape) for p in o["polys"]):
            h = max(h, float(o["height"]))
    return h


def build_rib(name, keys, front, back, d, parts, slots, outline, lay, zones, spec):
    inside = outline.buffer(-(BUMPER["margin"] + 0.5))
    pads, angles, clear, local = column_bumpers(d, keys, parts, slots, inside, spec.get("diode_gap", 0.5),
                                                spec.get("slot_overlap_max", 0.25), spec.get("front_shift", 0.0))
    _c0, n, u = key_axes(keys[0])
    centroid = 4 * BUMPER["d"] / 2 / (3 * math.pi)            # rib through the half disc's centroid
    c = np.array(pads[0]) - n * centroid
    proj = [float(np.dot(np.subtract(p, c), u)) for p in pads]
    s0 = min(float(np.dot(np.subtract(front, c), u)), min(proj) - 1.0)
    s1 = max(float(np.dot(np.subtract(back, c), u)), max(proj) + 1.0)
    ext = lay.wall_gap + lay.wall_t / 2
    p0, _ = place_end(c, u, s0, -1, outline, ext)
    p1, _ = place_end(c, u, s1, +1, outline, ext)
    r = cd.Rib(name, name, (round(float(p0[0]), 3), round(float(p0[1]), 3)),
               (round(float(p1[0]), 3), round(float(p1[1]), 3)), [], pads, clear)
    r.pad_angle = angles
    model = type("M", (), {"outline": outline})()
    cd.trim_ribs_for_clips([r], zones, model, lay)
    r.notches = rib_notches(r.p0, r.p1, d, lay)
    r.pad_drop = [part_drop(half_disc(p, a, BUMPER["d"] / 2), d) for p, a in zip(pads, angles)]
    r.local = list(local)
    return r


def rib_leg(r, outline, lay, clips, margin: float = 1.5, inset: float = 3.0) -> dict:
    """Leg from a rib's back end (pulled back from a snap clip) to the wall just past that clip's flex beam:
    it ties the rib to the wall and leaves the beam free. Two segments: a diagonal that stays `inset` mm
    inside the PCB edge, then a short straight piece into the wall. The joint is >= `margin` mm from the
    beam's slits, on the beam's root or tip side, whichever is nearer. Same height as the rib."""
    p0, p1 = np.array(r.p0), np.array(r.p1)
    u = (p1 - p0) / np.linalg.norm(p1 - p0)
    hit = LineString([p1, p1 + u * 60]).intersection(outline.exterior)
    hit = np.array(min(getattr(hit, "geoms", [hit]), key=lambda g: g.distance(Point(p1))).coords[0])
    clip = min(clips, key=lambda c: cd.clip_beam_zone(c, lay).distance(Point(hit)))
    pc, t, n = np.array([clip.x, clip.y]), np.array([clip.tx, clip.ty]), np.array([clip.nx, clip.ny])
    lo = -(lay.clip_lip_w / 2 + 0.1 + lay.clip_tip_ext + 0.6)   # tip slit (SCAD slit_w = 0.6)
    hi = lay.clip_len - lay.clip_lip_w / 2 + 0.7            # floor slit end at the beam root
    s_hit = float((hit - pc) @ t)
    beams = [cd.clip_beam_zone(c, lay, pad=0.3) for c in clips]
    h = lay.rib_w / 2
    best = None
    for side, s0, step in (("root", hi + margin + h, 0.25), ("tip", lo - margin - h, -0.25)):
        for k in range(80):
            s = s0 + k * step
            q = pc + t * s                                       # on the PCB edge
            m = q + n * inset                                    # bend point, inside the board
            w = q - n * (lay.wall_gap + lay.wall_t / 2)          # wall centre
            a = p1 - u * h
            segs = [(a, m + (m - a) / np.linalg.norm(m - a) * h), (m + n * h, w)]   # ends overlap at the bend
            body = unary_union([LineString(sg).buffer(h, cap_style=2) for sg in segs])
            if any(z.intersects(body) for z in beams):
                continue
            if best is None or abs(s - s_hit) < best[0]:
                best = (abs(s - s_hit), side, segs)
            break
    if best is None:
        raise SystemExit(f"{r.name}: no wall joint past clip {clip.name}")
    off, side, segs = best
    rnd = lambda v: [round(float(v[0]), 3), round(float(v[1]), 3)]
    return {"rib": r.name, "clip": clip.name, "side": side, "offset": round(off, 2),
            "segments": [rnd(a) + rnd(b) for a, b in segs]}


def symmetric_spot(mark, make, no_touch, inside, radius: float = 6.0, step: float = 0.25, on_axis=False):
    """Nearest spot to `mark` where the shape (left) and its mirror (right) are both on empty PCB."""
    margin = BUMPER["margin"]
    best = None
    rng = np.arange(-radius, radius + 1e-9, step)
    for dx in ([0.0] if on_axis else rng):
        for dy in rng:
            c = (mark[0] + dx, mark[1] + dy)
            shapes = [make(c, "L"), make((-c[0], c[1]), "R")]
            if not all(inside.contains(s) for s in shapes):
                continue
            clear = min(no_touch.distance(s) for s in shapes)
            if clear < margin:
                continue
            dist = math.hypot(dx, dy)
            if best is None or dist < best[0]:
                best = (dist, c, clear)
    if best is None:
        raise SystemExit(f"bumper mark {mark}: no symmetric empty spot within {radius} mm")
    return (round(best[1][0], 3), round(best[1][1], 3)), round(float(best[2]), 3)


def riser_spot(d, mark, no_touch, inside, gap: float, radius: float = 6.0):
    """Half bumper near `mark`, beside the nearest key's diode: straight edge parallel to that key's column,
    `gap` mm from the diode, round side away from it. Its x-mirror must be on empty PCB too (the right
    riser is the exact mirror). Returns (centre, clearance, angle)."""
    r, margin = BUMPER["d"] / 2, BUMPER["margin"]
    key = min((k for k in d["keys"] if (k[0] < 0) == (mark[0] < 0)), key=lambda k: math.dist(key_axes(k)[0], mark))
    c, n, t = key_axes(key)
    dio = own_diode(d, key)
    side = 1.0 if (np.subtract(mark, dio.centroid.coords[0])) @ n > 0 else -1.0
    proj = [(np.array(q) - c) @ n for q in dio.exterior.coords]
    s = (max(proj) + gap) if side > 0 else (min(proj) - gap)
    ang = round(math.degrees(math.atan2(side * n[1], side * n[0])), 2)
    tm = float(np.subtract(mark, c) @ t)
    for dt in sorted(np.arange(-radius, radius + 1e-9, 0.05), key=abs):
        p = c + n * s + t * (tm + dt)
        shapes = [half_disc(p, ang, r), half_disc(mirror(p), mirror_angle(ang), r)]
        if not all(inside.contains(h) for h in shapes):
            continue
        clear = min(no_touch.distance(h) for h in shapes)
        if clear >= margin:
            return (round(float(p[0]), 3), round(float(p[1]), 3)), round(float(clear), 3), ang
    raise SystemExit(f"riser mark {mark}: no spot beside the diode within {radius} mm")


def spines(d, spec, outline, lay, beams, locks) -> list:
    """Horizontal (left-right) stiffening spines, one per `spines` entry, left half, mirrored to the right.
    Each runs at constant PCB y from the outer wall (joined: ends at the wall centre line) to `inner_x`
    (free end) or to the next wall. A wall end that would touch a clip beam or a wrist-lock housing is
    pulled back until it is just clear of them (a free end, >= 1 mm inside the PCB edge). Same height as the ribs."""
    out = []
    h = lay.rib_w / 2
    wall_c = lay.wall_gap + lay.wall_t / 2
    keep = [z.buffer(0.3) for z in beams]
    for w in locks:                                   # wrist housing + ramps (+ margin), plan approx.
        p, e, nn = np.array(w[:2]), np.array(w[2:4]), np.array(w[4:6])
        L = 6.0 + 5.0 + 1.0
        keep.append(Polygon([p - e * L - nn * 4.0, p + e * L - nn * 4.0, p + e * L + nn * 3.0, p - e * L + nn * 3.0]))
    edge = outline.exterior
    for sp in spec.get("spines", []):
        y = float(sp["y"])
        xs = sorted(g.x for g in getattr(LineString([(-400, y), (0, y)]).intersection(edge), "geoms",
                                         [LineString([(-400, y), (0, y)]).intersection(edge)]))
        def wall_centre(x_w, dirn):                     # walk outward from the PCB edge to the wall centre line
            x = x_w
            while outline.contains(Point(x, y)) or Point(x, y).distance(edge) < wall_c:
                x -= dirn * 0.05
            return x
        x0 = wall_centre(xs[0], 1.0)
        x1 = float(sp["inner_x"]) if "inner_x" in sp else wall_centre(xs[1], -1.0)
        # free part of the line: minus the blocked zones (grown by half the spine width), longest piece
        blocked = unary_union(keep).buffer(h)
        free = LineString([(x0, y), (x1, y)]).difference(blocked)
        piece = max(getattr(free, "geoms", [free]), key=lambda g: g.length)
        a_, b_ = sorted([piece.coords[0][0], piece.coords[-1][0]])
        ends = []
        for xe, xw, dirn in ((a_, x0, 1.0), (b_, x1, -1.0)):
            if abs(xe - xw) < 1e-6:
                ends.append((xe, "free" if (dirn < 0 and "inner_x" in sp) else "wall"))
                continue
            while not outline.buffer(-1.0).contains(Point(xe, y)):   # a free end stays >= 1 mm inside
                xe += dirn * 0.25
            ends.append((xe, "free"))
        (xa, ka), (xb, kb) = ends
        out.append({"name": sp["name"], "y": y, "segment": [round(xa, 3), y, round(xb, 3), y], "ends": [ka, kb]})
    return out


def wrist_locks(d, spec, beams) -> list:
    """Wrist-rest locks on the front wall: [x, y, ex, ey, nx, ny] per lock (PCB frame), e = unit along the
    edge, n = outward. Placed at `fractions` of the left half's front edge (from the centre end), mirrored
    to the right; a boss (+ 2 mm) must not touch a clip beam."""
    ws = spec.get("wrist_locks")
    if not ws:
        return []
    out = np.array(d["outline"][:-1] if d["outline"][0] == d["outline"][-1] else d["outline"])
    segs = [(out[i], out[(i + 1) % len(out)]) for i in range(len(out))]
    front = [q for q in segs if (q[0][0] + q[1][0]) / 2 < -1.0                # left half, near the front
             and (q[0][1] + q[1][1]) / 2 < d["features"]["front_y"] + 60]
    a, b = max(front, key=lambda q: np.linalg.norm(q[1] - q[0]))           # the slanted front edge
    if a[0] < b[0]:
        a, b = b, a                                                     # a = centre end
    e = (b - a) / np.linalg.norm(b - a)
    nrm = np.array([e[1], -e[0]])
    if Polygon(d["outline"]).contains(Point(a + (b - a) / 2 + nrm)):
        nrm = -nrm                                                      # outward
    res = []
    for f in ws["fractions"]:
        p = a + (b - a) * f
        boss = LineString([p - e * ws["boss_w"] / 2, p + e * ws["boss_w"] / 2]).buffer(2.0 + 2.0, cap_style=2)
        if any(z.intersects(boss) for z in beams):
            raise SystemExit(f"wrist lock at {f}: too close to a snap clip")
        for q, ee, nn in ((p, e, nrm), (np.array(mirror(p)), e * [1, -1], nrm * [-1, 1])):
            res.append([round(float(v), 4) for v in (*q, *ee, *nn)])
    return res


# ------------------------------------------------------------------ main
def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--layout", default=os.path.join(ROOT, "data", "rib_layout.json"))
    a = ap.parse_args()
    data_path = os.path.join(ROOT, "data", "pcb_data.json")
    with open(data_path, encoding="utf-8") as fh:
        d = json.load(fh)
    with open(a.layout, encoding="utf-8") as fh:
        spec = json.load(fh)
    lay = cd.Layout(**{k: v for k, v in d["layout"].items() if k in cd.Layout.__dataclass_fields__
                       and k != "rib_gaps"})
    outline = Polygon(d["outline"])
    solder = solder_surfaces_bottom()
    parts = no_touch_from_data(d, solder, slots=False)
    slots = unary_union([Polygon(c).buffer(0) for c in d["cutouts"]])
    no_touch = no_touch_from_data(d, solder)
    zones = [cd.Clip(**c) for c in d["clips"]]
    r_b = BUMPER["d"] / 2
    inside = outline.buffer(-(BUMPER["margin"] + 0.5))

    # ribs: left from the layout, right from the same column on the right half
    ribs = []
    for side in "LR":
        cols = columns(d, side)
        for rs in spec["ribs"]:
            name = side + ":" + rs["name"].split(":", 1)[1]
            front, back = (rs["front"], rs["back"]) if side == "L" else (mirror(rs["front"]), mirror(rs["back"]))
            keys = [k for i, k in enumerate(cols[rs["column"] - 1], 1) if i not in rs.get("skip_keys", [])]
            ribs.append(build_rib(name, keys, front, back, d, parts, slots, outline, lay, zones, spec))
    legs = [rib_leg(r, outline, lay, zones) for r in ribs if "p1" in r.trimmed]

    # risers: half bumpers beside the nearest diode, parallel to its key column; right = exact mirror
    risers = [riser_spot(d, m, no_touch, inside, spec.get("diode_gap", 0.5)) for m in spec.get("risers", [])]

    beams = [cd.clip_beam_zone(cd.Clip(**c), lay, pad=0.3) for c in d["clips"]]
    exact = [(p, 0.0) for p in spec.get("side_pads", [])] + [(p[:2], p[2]) for p in spec.get("edge_pads", [])]
    for p, ang in exact:                         # exact positions (side notch, clip edges): checked, not moved
        h = half_disc(p, ang, r_b)
        clear = no_touch.distance(h)
        if clear < BUMPER["margin"] or not outline.buffer(-0.3).contains(h):
            raise SystemExit(f"exact pad {p}: not on empty PCB (clearance {clear:.2f} mm)")
        if any(z.intersects(h.buffer(0.4)) for z in beams):       # printed pad = bumper + 0.4 mm rim
            raise SystemExit(f"exact pad {p}: its printed pad would tie a clip beam to the floor")
        risers.append((tuple(p), round(float(clear), 3), ang))

    # full posts: full Ø7 bumpers, mirrored; one on the centre line is split between the halves
    posts = [symmetric_spot(m, lambda c, _s: disc(c, r_b), no_touch, inside, on_axis=abs(m[0]) < 1e-6)
             for m in spec.get("full_posts", [])]

    def both_sides(items):
        pts, angs, drops = [], [], []
        for (p, _c, ang) in items:
            for q, a_ in ((list(p), ang), (mirror(p), mirror_angle(ang))):
                pts.append(q); angs.append(a_); drops.append(part_drop(half_disc(q, a_, r_b), d))
        return pts, angs, drops

    d["risers"], d["riser_angle"], d["riser_drop"] = both_sides(risers)
    cpts = []
    for p, _c in posts:
        cpts += [list(p)] if abs(p[0]) < 1e-6 else [list(p), mirror(p)]
    d["center_posts"] = cpts
    d["center_post_angle"] = [None] * len(cpts)                 # None = full round bumper
    d["center_post_drop"] = [part_drop(disc(p, r_b), d) for p in cpts]

    d["rib_legs"] = legs
    d.pop("wrist_notches", None); d.pop("wrist_notch", None)
    d["wrist_locks"] = wrist_locks(d, spec, beams)
    sl = spines(d, spec, outline, lay, [cd.clip_beam_zone(c, lay) for c in zones], d["wrist_locks"])
    d["spines"] = sl + [{"name": s["name"], "y": s["y"], "ends": s["ends"],
                         "segment": [-s["segment"][0], s["y"], -s["segment"][2], s["y"]]} for s in sl]
    for s in sl:
        print(f"spine {s['name']}  y={s['y']}  x {s['segment'][0]} .. {s['segment'][2]}  ends {s['ends']}")
    # battery bay: rim through the front posts and the central risers, left front -> right front
    n_r = 2 * len(spec.get("risers", []))
    cr = [p for p in d["risers"][:n_r]]
    posts = [p for p in d["center_posts"] if abs(p[0]) > 1e-6]
    left = sorted([p for p in cr if p[0] < 0], key=lambda q: q[1])
    right = sorted([p for p in cr if p[0] > 0], key=lambda q: -q[1])
    d["battery_bay"] = [min((p for p in posts if p[0] < 0), key=lambda q: q[1])] + left + right + \
                       [min((p for p in posts if p[0] > 0), key=lambda q: q[1])]
    d["ribs"] = [dict(vars(r), profile=cd.rib_profile(r)) for r in ribs]
    d["layout"].update(pcb_bumper_d=BUMPER["d"], pcb_bumper_h=BUMPER["h"], pcb_bumper_shape="half",
                       bumper_margin=BUMPER["margin"])
    d["layout"]["rib_gaps"] = []
    d["layout"]["rib_source"] = os.path.relpath(a.layout, ROOT)
    with open(data_path, "w", encoding="utf-8") as fh:
        json.dump(d, fh, indent=1)
    ep.write_scad(d, os.path.join(ROOT, "scad", "chocofly_pcb_data.scad"))
    ep.plot(d, os.path.join(ROOT, "docs", "img", "layout_plan.png"))
    for r in d["ribs"]:
        L = math.dist(r["p0"], r["p1"])
        print(f"{r['name']:5} len {L:5.1f} mm  bumpers {len(r['pads'])}  angle {r['pad_angle'][0]:7.2f}°  local {r['local']}"
              f"  min clearance {min(r['pad_clearance']):.2f} mm  drops {r['pad_drop']}")
    print(f"risers {d['risers']} angles {d['riser_angle']} drops {d['riser_drop']}")
    print(f"full posts {d['center_posts']} drops {d['center_post_drop']}")
    print(f"wrist locks {d['wrist_locks']}")
    print(f"battery bay {d['battery_bay']}")
    for g in legs:
        print(f"leg {g['rib']:4} {g['segments']}  past clip {g['clip']} on the {g['side']} side, sideways {g['offset']} mm")


if __name__ == "__main__":
    main()
