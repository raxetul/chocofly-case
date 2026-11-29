"""Derive case layout data (ribs, bumper pads, clips, desk feet) from the Chocofly v3.0 KiCad board.

All geometry returned by this module is in *top-view* coordinates of the PCB plane:
x to the right, y towards the back of the keyboard (KiCad y negated), millimetres.
Heights of bottom-side parts are measured downwards from the PCB bottom face.

The envelope numbers in ``Envelope`` are estimates for a hot-swap build with
through-hole DO-35 diodes laid on the bottom (as in the reference photos);
measure your own board and adjust them if needed.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union, nearest_points

from kicadlib import board as kb
from kicadlib import outline as ko

# --------------------------------------------------------------------------------------
# Configuration
# --------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Envelope:
    """Height (mm below PCB bottom) of parts on the underside. VERIFY on your build."""
    socket: float = 1.85        # Kailh PG1350 hot-swap socket
    diode: float = 2.30         # 1N4148 DO-35 lying flat + solder
    shaft: float = 0.60         # Choc centre shaft / pegs through a 1.6 mm PCB
    mcu_pins: float = 2.00      # ProMicro header pins, trimmed
    encoder: float = 4.00       # EVQWGD001 roller poking through its slot
    misc_pins: float = 1.50     # reset switch, battery pads, other THT joints


@dataclass(frozen=True)
class Layout:
    rib_gaps: tuple[str, ...] = ("B|C", "C|D", "D|E", "E|F")   # per half; see COLUMNS
    rib_w: float = 1.6
    rib_air: float = 0.5                 # side clearance rib <-> parts
    pcb_bumper_d: float = 5.0            # largest PCB-side bumper you plan to use
    bumper_margin: float = 0.4           # bumper edge <-> any part/hole/slot
    pads_per_rib: int = 4
    center_posts: bool = True            # 2 extra pads per half under the thumb/centre area
    clip_len: float = 14.0               # horizontal cantilever length
    clip_lip_w: float = 5.0              # lip width along the edge
    clip_tip_ext: float = 4.1            # beam extension past the lip on the tip side (SCAD clip_tip_ext)
    lip_overlap: float = 0.6             # lip reach over the PCB top face
    keycap_cell: float = 17.5            # Chosfox spacing; used as keycap keep-out
    keycap_margin: float = 0.5
    wall_gap: float = 0.3
    wall_t: float = 2.0                  # 5 lines (PLA, stiffer case); clip beams are recessed to clip_beam_t
    desk_bumper_inset: float = 8.0


# Key columns per half, inner (index) -> outer (pinky). The switch footprint is NOT mirrored
# between halves, so every key has its free "island" (best bumper spot) at the same local
# offset; ribs therefore run through different columns' islands in each half.
COLUMNS = {
    "R": {"A": ["SW11", "SW27", "SW43", "SW59"], "B": ["SW4", "SW19", "SW35", "SW51"],
          "C": ["SW12", "SW28", "SW44", "SW60"], "D": ["SW5", "SW20", "SW36", "SW52"],
          "E": ["SW13", "SW29", "SW45", "SW61"], "F": ["SW6", "SW21", "SW37", "SW53"]},
    "L": {"A": ["SW9", "SW24", "SW40", "SW56"], "B": ["SW3", "SW16", "SW32", "SW48"],
          "C": ["SW8", "SW23", "SW39", "SW55"], "D": ["SW2", "SW15", "SW31", "SW47"],
          "E": ["SW7", "SW22", "SW38", "SW54"], "F": ["SW1", "SW14", "SW30", "SW46"]},
}


# Kailh PG1350 hot-swap socket body, footprint-local (KiCad y down), from the footprint's B.Fab layer:
# two bodies joined by an arc, each with a solder tab (Z shape), + 0.2 mm tolerance. The free corners
# of the old 14.4 x 7.1 mm box are where the rib bumpers sit.
SOCKET_LOCAL = unary_union([
    box(-2.0, -8.2, 2.0, -3.7), box(-4.5, -7.25, -2.0, -4.75),        # left body + tab
    box(2.5, -6.2, 7.0, -1.5), box(7.0, -5.0, 9.5, -2.5),             # right body + tab
    Polygon([(2.0, -7.7), (2.0, -6.7), (2.15, -6.35), (2.5, -6.2), (2.5, -2.2), (2.06, -3.26), (1.0, -3.7)]).convex_hull,
]).buffer(0.2, join_style=2)


# --------------------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------------------

def to_top(geom):
    """KiCad board coords (y down) -> top-view coords (y up)."""
    return affinity.scale(geom, 1.0, -1.0, origin=(0, 0))


def pt_top(p) -> tuple[float, float]:
    return (float(p[0]), -float(p[1]))


def _rect(fp: kb.Footprint, x0, x1, y0, y1) -> Polygon:
    return Polygon([fp.to_board(p) for p in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))])


def _circle(p, r) -> Polygon:
    return Point(p).buffer(r, quad_segs=8)


# --------------------------------------------------------------------------------------
# Board model
# --------------------------------------------------------------------------------------

@dataclass
class BoardModel:
    outline: Polygon                    # exact PCB outline (top view)
    pocket: Polygon                     # outline with tiny edge notches filled
    cutouts: list[Polygon]              # internal Edge.Cuts loops
    keys: list[tuple[float, float, float]]
    obstacles: dict[str, tuple[object, float]]   # name -> (geometry, height below PCB)
    no_touch: object                    # anything a bumper must not sit on
    fp: dict[str, kb.Footprint] = field(default_factory=dict)


def build_board_model(kicad_path: str, env: Envelope = Envelope(),
                      installed_encoders=("ENC1", "ENC2")) -> BoardModel:
    b = kb.load(kicad_path)
    loops = ko.chain(b.edge_polylines())
    outline_k = Polygon(loops[0])
    cut_k = [Polygon(lp) for lp in loops[1:]]

    socket, diode, shaft, holes, mcu, enc, misc = [], [], [], [], [], [], []
    for f in b.footprints:
        if f.lib.startswith("Kailh"):
            socket.append(Polygon([f.to_board(p) for p in SOCKET_LOCAL.exterior.coords]))
            shaft.append(_circle(f.to_board((0, 0)), 1.9))
            shaft += [_circle(f.to_board((x, 0)), 1.1) for x in (-5.5, 5.5)]
            holes += [_circle(f.to_board(q), 1.2) for q in ((0, 5.9), (-5, 3.8))]
        elif f.lib.startswith("diode"):
            diode.append(_rect(f, -8.0, 0.9, -1.25, 1.25))
        elif f.lib == "ProMicro":
            mcu += [_circle(p.pos, 1.3) for p in f.pads]
        elif f.lib == "EVQWGD001":
            if f.ref in installed_encoders:
                enc.append(_rect(f, 4.2, 10.0, -8.2, 8.9))
            misc += [_circle(p.pos, 1.3) for p in f.pads]
        else:
            misc += [_circle(p.pos, 1.1) for p in f.pads if p.kind in ("thru_hole", "np_thru_hole")]

    obstacles_k = {
        "socket": (unary_union(socket), env.socket),
        "diode": (unary_union(diode), env.diode),
        "shaft": (unary_union(shaft), env.shaft),
        "mcu_pins": (unary_union(mcu), env.mcu_pins),
        "encoder": (unary_union(enc), env.encoder),
        "misc_pins": (unary_union(misc), env.misc_pins),
    }
    no_touch_k = unary_union([g for g, _h in obstacles_k.values()] + holes + cut_k)

    outline = to_top(outline_k)
    pocket = outline.buffer(1.0, join_style="round").buffer(-1.0, join_style="round")
    pocket = unary_union([pocket, outline])
    return BoardModel(
        outline=outline,
        pocket=Polygon(pocket.exterior),
        cutouts=[to_top(c) for c in cut_k],
        keys=[(f.at[0], -f.at[1], f.at[2]) for f in b.by_lib("Kailh")],
        obstacles={k: (to_top(g), h) for k, (g, h) in obstacles_k.items()},
        no_touch=to_top(no_touch_k),
        fp={f.ref: f for f in b.footprints},
    )


def keycap_cells(model: BoardModel, cell: float) -> object:
    h = cell / 2
    cells = []
    for x, y, rot in model.keys:
        sq = Polygon([(-h, -h), (h, -h), (h, h), (-h, h)])
        cells.append(affinity.translate(affinity.rotate(sq, rot, origin=(0, 0)), x, y))
    return unary_union(cells)


# --------------------------------------------------------------------------------------
# Ribs and PCB-side bumper pads
# --------------------------------------------------------------------------------------

def _column_axis(model: BoardModel, refs: list[str]):
    pts = np.array([pt_top(model.fp[r].at[:2]) for r in refs])
    c = pts.mean(axis=0)
    d = np.linalg.svd(pts - c)[2][0]
    return c, (d if d[1] > 0 else -d)          # unit direction pointing to the back (+y)


def _longest_piece(geom) -> LineString:
    if geom.geom_type == "LineString":
        return geom
    return max(geom.geoms, key=lambda g: g.length)


ISLAND_LOCAL = (4.25, 4.25)   # free spot below/right of the centre shaft, same in every key


def key_island(model: BoardModel, ref: str, step: float = 0.125,
               window: float = 1.75) -> tuple[tuple[float, float], float]:
    """Best bumper spot of a key: max clearance near the canonical local island position."""
    import shapely
    f = model.fp[ref]
    gx = np.arange(ISLAND_LOCAL[0] - window, ISLAND_LOCAL[0] + window + 1e-9, step)
    gy = np.arange(ISLAND_LOCAL[1] - window, ISLAND_LOCAL[1] + window + 1e-9, step)
    pts = [pt_top(f.to_board((x, y))) for x in gx for y in gy]
    geo = shapely.points(pts)
    d = np.where(shapely.contains(model.outline, geo), shapely.distance(geo, model.no_touch), -1)
    i = int(np.argmax(d))
    return pts[i], float(d[i])


@dataclass
class Rib:
    name: str
    column: str
    p0: tuple[float, float]       # front end
    p1: tuple[float, float]       # back end
    notches: list[tuple[float, float, float, float, float]]   # x0,y0,x1,y1,part height
    pads: list[tuple[float, float]]
    pad_clearance: list[float]
    trimmed: list[str] = field(default_factory=list)


def _island_column_for_gap(half: str, gap: str) -> str:
    """Island sits on the key's local +x side: outer side on the right half, inner side on the left."""
    inner, outer = gap.split("|")
    return inner if half == "R" else outer


def plan_ribs(model: BoardModel, lay: Layout = Layout()) -> list[Rib]:
    ribs: list[Rib] = []
    ext = lay.wall_gap + lay.wall_t / 2
    for half in ("L", "R"):
        for gap in lay.rib_gaps:
            col = _island_column_for_gap(half, gap)
            refs = COLUMNS[half][col]
            _c, d = _column_axis(model, refs)
            islands = [key_island(model, r) for r in refs]
            pts = np.array([p for p, _ in islands])
            n = np.array([d[1], -d[0]])
            off = float(np.mean(pts @ n))
            base = n * off + d * float(np.mean(pts @ d))
            ln = _longest_piece(LineString([base - d * 250, base + d * 250]).intersection(model.outline))
            (x0, y0), (x1, y1) = ln.coords[0], ln.coords[-1]
            if y0 > y1:
                (x0, y0), (x1, y1) = (x1, y1), (x0, y0)
            p0 = np.array([x0, y0]) - d * ext
            p1 = np.array([x1, y1]) + d * ext
            line = LineString([p0, p1])
            notches = []
            for _k, (g, h) in model.obstacles.items():
                hit = line.intersection(g.buffer(lay.rib_w / 2 + lay.rib_air))
                for seg in getattr(hit, "geoms", [hit]):
                    if seg.is_empty or seg.length < 1e-6:
                        continue
                    (ax, ay), (bx, by) = seg.coords[0], seg.coords[-1]
                    notches.append((round(ax, 3), round(ay, 3), round(bx, 3), round(by, 3), round(h, 3)))
            # pads: islands projected onto the rib line (they are within ~0.3 mm of it)
            pads, clear = [], []
            for p, _dist in islands:
                s0 = line.project(Point(p))
                # slide along the rib (+-4 mm) to the spot with the most clearance
                cands = [line.interpolate(s) for s in np.arange(s0 - 4.0, s0 + 4.0 + 1e-9, 0.125)
                         if 0.0 < s < line.length]
                q = max(cands, key=lambda c: model.no_touch.distance(c) - 0.01 * abs(line.project(c) - s0))
                pads.append((round(q.x, 3), round(q.y, 3)))
                clear.append(round(float(model.no_touch.distance(q)), 3))
            need = lay.pcb_bumper_d / 2 + lay.bumper_margin
            keep = [(p, c) for p, c in zip(pads, clear) if c >= need][:lay.pads_per_rib]
            ribs.append(Rib(f"{half}:{gap}", f"{half}{col}", (round(p0[0], 3), round(p0[1], 3)),
                            (round(p1[0], 3), round(p1[1], 3)), notches,
                            [p for p, _ in keep], [c for _, c in keep]))
    return ribs


def rib_profile(r: Rib) -> list[tuple[float, float, float]]:
    """Merged notch intervals along a rib as (s0, s1, part_height), s measured from p0."""
    p0, p1 = np.array(r.p0), np.array(r.p1)
    L = float(np.linalg.norm(p1 - p0))
    u = (p1 - p0) / L
    iv = []
    for x0, y0, x1, y1, h in r.notches:
        s0 = float(np.dot(np.array([x0, y0]) - p0, u))
        s1 = float(np.dot(np.array([x1, y1]) - p0, u))
        s0, s1 = sorted((max(0.0, min(L, s0)), max(0.0, min(L, s1))))
        if s1 - s0 > 1e-3:
            iv.append([s0, s1, h])
    # split into elementary pieces, keep the max height per piece, then merge equal neighbours
    cuts = sorted({v for a, b, _ in iv for v in (a, b)})
    pieces = []
    for a, b in zip(cuts[:-1], cuts[1:]):
        hs = [h for s0, s1, h in iv if s0 <= a + 1e-9 and s1 >= b - 1e-9]
        if hs:
            pieces.append([a, b, max(hs)])
    merged = []
    for a, b, h in pieces:
        if merged and abs(merged[-1][1] - a) < 1e-6 and merged[-1][2] == h:
            merged[-1][1] = b
        else:
            merged.append([a, b, h])
    return [(round(a, 3), round(b, 3), round(h, 3)) for a, b, h in merged]


def plan_center_posts(model: BoardModel, lay: Layout = Layout()) -> list[tuple[float, float]]:
    """Two extra pads per half in the free centre/thumb area (optional)."""
    if not lay.center_posts:
        return []
    r = lay.pcb_bumper_d / 2 + lay.bumper_margin
    ok = model.outline.buffer(-(r + 0.2)).difference(model.no_touch.buffer(r))
    posts = []
    for target in ((12.0, 2.0), (12.0, 26.0)):
        cands = [Point(target[0] + dx, target[1] + dy) for dx in np.arange(-6, 6.1, 0.5)
                 for dy in np.arange(-6, 6.1, 0.5)]
        cands = [p for p in cands if ok.contains(p) and p.x > 6.0]
        p = max(cands, key=lambda q: model.no_touch.distance(q) - 0.05 * q.distance(Point(target)))
        posts += [(round(p.x, 3), round(p.y, 3)), (round(-p.x, 3), round(p.y, 3))]
    return posts


# --------------------------------------------------------------------------------------
# Snap clips ("hug points")
# --------------------------------------------------------------------------------------

@dataclass
class Clip:
    name: str
    x: float           # lip centre on the PCB outline
    y: float
    tx: float          # unit tangent: lip -> beam root
    ty: float
    nx: float          # unit inward normal (towards PCB centre)
    ny: float
    margin_keycap: float


def straight_edges(poly: Polygon, min_len: float = 20.0):
    """Long straight edges of the outline as (a, b, outward_normal)."""
    simp = poly.simplify(0.02)
    pts = list(simp.exterior.coords)
    ccw = simp.exterior.is_ccw
    out = []
    for a, b in zip(pts[:-1], pts[1:]):
        L = math.dist(a, b)
        if L < min_len:
            continue
        tx, ty = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        nx, ny = (ty, -tx) if ccw else (-ty, tx)        # outward
        out.append((a, b, (nx, ny)))
    return out


def plan_clips(model: BoardModel, lay: Layout = Layout(),
               exclusions: list[tuple[float, float, float]] = ()) -> list[Clip]:
    """Horizontal-cantilever snap clips, planned on the right half and mirrored (symmetric case).

    Targets: 2 per side on the front (bottom) diagonal edge (36 % / 64 %, 10 mm closer together than
    the first 28 % / 72 % plan), 3 per side on the top edges (1 on the flat top, 2 on the slanted top),
    1 per side on the outer side edge -> 4 bottom + 6 top + 2 side hug points.
    """
    caps = keycap_cells(model, lay.keycap_cell)
    edges = straight_edges(model.outline)
    excl = [(abs(x), y, r) for x, y, r in exclusions]

    def edge_of(kind: str):
        sel = []
        for a, b, (nx, ny) in edges:
            mx = (a[0] + b[0]) / 2
            if mx <= 0:
                continue
            if (kind == "front" and ny < -0.3 and mx > 45) or (kind == "top_flat" and ny > 0.99) \
                    or (kind == "top_slant" and 0.3 < ny < 0.99 and mx > 20) \
                    or (kind == "side" and nx > 0.99 and mx > 100):
                sel.append((a, b, (nx, ny)))
        return max(sel, key=lambda e: math.dist(e[0], e[1]))

    def evaluate(a, b, onrm, u, root_sign):
        L = math.dist(a, b)
        e = (np.array(b) - np.array(a)) / L
        t = e * root_sign
        p = np.array(a) + e * u
        n = -np.array(onrm)
        tip_end = p - t * (lay.clip_lip_w / 2 + lay.clip_tip_ext + 1.0)
        root_end = p + t * (lay.clip_len - lay.clip_lip_w / 2 + 1.0)
        for q in (tip_end, root_end):
            s = float(np.dot(q - np.array(a), e))
            if s < 1.0 or s > L - 1.0:
                return None
        half = lay.clip_lip_w / 2
        lip = Polygon([p - t * half, p + t * half, p + t * half + n * lay.lip_overlap,
                       p - t * half + n * lay.lip_overlap])
        margin = lip.distance(caps)
        if margin < lay.keycap_margin:
            return None
        if any(Point(p).distance(Point(ex, ey)) < er for ex, ey, er in excl):
            return None
        return p, t, n, margin

    plan = [("front", 0.36), ("front", 0.64), ("top_flat", 0.5), ("top_slant", 0.22), ("top_slant", 0.70),
            ("side", 0.5)]
    right = []
    for kind, frac in plan:
        a, b, onrm = edge_of(kind)
        L = math.dist(a, b)
        found = None
        window = 0.12 * L
        for u in np.arange(max(0.0, frac * L - window), min(L, frac * L + window) + 1e-9, 0.5):
            for rs in ((1, -1) if frac < 0.5 else (-1, 1)):
                r = evaluate(a, b, onrm, float(u), rs)
                # prefer keycap margin (capped at 3 mm), then closeness to the target
                if r:
                    score = min(r[3], 3.0) - 0.02 * abs(u - frac * L)
                    if found is None or score > found[0]:
                        found = (score, r)
        found = found[1] if found else None
        if not found:
            raise RuntimeError(f"no valid clip position on the {kind} edge")
        p, t, n, margin = found
        right.append((kind, frac, p, t, n, margin))
    clips = []
    for tag, sx in (("R", 1.0), ("L", -1.0)):
        for kind, frac, p, t, n, margin in right:
            clips.append(Clip(f"{tag}:{kind}:{frac}", round(sx * float(p[0]), 3), round(float(p[1]), 3),
                              round(sx * float(t[0]), 5), round(float(t[1]), 5),
                              round(sx * float(n[0]), 5), round(float(n[1]), 5), round(float(margin), 2)))
    return clips


def clip_beam_zone(c: Clip, lay: Layout = Layout(), pad: float = 2.0) -> Polygon:
    """Plan area occupied by a clip's flex beam + its floor slit (plus a safety pad)."""
    p = np.array([c.x, c.y]); t = np.array([c.tx, c.ty]); n = np.array([c.nx, c.ny])
    a = p - t * (lay.clip_lip_w / 2 + lay.clip_tip_ext + 1.0 + pad)
    b = p + t * (lay.clip_len - lay.clip_lip_w / 2 + pad)
    out = -(lay.wall_gap + lay.wall_t + 1.0)
    inn = 1.5 + pad
    return Polygon([a + n * out, b + n * out, b + n * inn, a + n * inn])


def trim_ribs_for_clips(ribs: list[Rib], clips: list[Clip], model: BoardModel,
                        lay: Layout = Layout(), gap_to_pcb_edge: float = 2.5) -> None:
    """A rib must not tie a clip's flex beam to the floor: pull such rib ends back from the wall."""
    zones = [clip_beam_zone(c, lay) for c in clips]
    for r in ribs:
        for end_attr, other_attr in (("p0", "p1"), ("p1", "p0")):
            end, other = np.array(getattr(r, end_attr)), np.array(getattr(r, other_attr))
            if not any(z.contains(Point(end)) or z.intersects(LineString([end, other]).buffer(lay.rib_w / 2))
                       and z.distance(Point(end)) < 3.0 for z in zones):
                continue
            u = (other - end) / np.linalg.norm(other - end)
            s = 0.0
            while s < 30 and (model.outline.exterior.distance(Point(end + u * s)) < gap_to_pcb_edge
                              or any(z.intersects(Point(end + u * s).buffer(lay.rib_w / 2)) for z in zones)):
                s += 0.25
            new = end + u * s
            setattr(r, end_attr, (round(float(new[0]), 3), round(float(new[1]), 3)))
            r.trimmed.append(end_attr)


# --------------------------------------------------------------------------------------
# Desk feet
# --------------------------------------------------------------------------------------

def plan_desk_bumpers(model: BoardModel, lay: Layout = Layout()) -> list[tuple[float, float]]:
    inset = model.pocket.buffer(-lay.desk_bumper_inset + lay.wall_gap + lay.wall_t)
    ring = inset.exterior
    targets = [(30, -30), (90, -10), (160, 36), (160, 115), (22, 100)]
    out = []
    for tx, ty in targets:
        for sx in (1, -1):
            p = nearest_points(ring, Point(sx * tx, ty))[0]
            out.append((round(p.x, 2), round(p.y, 2)))
    return out


# --------------------------------------------------------------------------------------
# Everything for export
# --------------------------------------------------------------------------------------

def features(model: BoardModel) -> dict:
    f = model.fp
    mcu = [pt_top(p.pos) for p in f["MCU1"].pads]
    notch_bottom = max(y for x, y in model.outline.exterior.coords if abs(x) < 5)
    return {
        "front_y": round(min(y for _x, y in model.outline.exterior.coords), 4),
        "back_y": round(max(y for _x, y in model.outline.exterior.coords), 4),
        "notch_bottom_y": round(notch_bottom, 4),
        "mcu_pins": [[round(x, 3), round(y, 3)] for x, y in mcu],
        "battery_pads": [list(map(lambda v: round(v, 3), pt_top(f[r].pads[0].pos))) for r in ("P1", "P2")],
        "power_switch": {r: [round(f[r].at[0], 3), round(-f[r].at[1], 3), f[r].at[2]] for r in ("SW63", "SW64")},
        "reset_switch": [round(f["SW62"].at[0], 3), round(-f["SW62"].at[1], 3), f["SW62"].at[2]],
        "encoders": {r: [round(f[r].at[0], 3), round(-f[r].at[1], 3), f[r].at[2]] for r in ("ENC1", "ENC2")},
    }
