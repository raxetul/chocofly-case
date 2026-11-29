"""Load a KiCad 8 board file: footprints, pads and graphics in board coordinates.

Board coordinates are KiCad's native frame: millimetres, x to the right,
y pointing DOWN on screen, rotations counter-clockwise on screen.
The footprint transform used here was validated against the manufactured
drill file (all 404 plated holes match to < 1 um), see tests/test_unit_pcb.py.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Iterator

from . import sexpr

Point = tuple[float, float]


def xform(at: tuple[float, float, float], pt: Point) -> Point:
    """Footprint-local point -> board coordinates (KiCad convention)."""
    x0, y0, deg = at
    t = math.radians(deg)
    x, y = pt
    return (x0 + x * math.cos(t) + y * math.sin(t),
            y0 - x * math.sin(t) + y * math.cos(t))


def inverse_xform(at: tuple[float, float, float], pt: Point) -> Point:
    """Board coordinates -> footprint-local point."""
    x0, y0, deg = at
    t = math.radians(deg)
    dx, dy = pt[0] - x0, pt[1] - y0
    return (dx * math.cos(t) - dy * math.sin(t),
            dx * math.sin(t) + dy * math.cos(t))


def arc_points(start: Point, mid: Point, end: Point, seg_len: float = 0.5) -> list[Point]:
    """Sample a KiCad 3-point arc (start -> mid -> end) into a polyline."""
    (x1, y1), (x2, y2), (x3, y3) = start, mid, end
    d = 2 * (x1 * (y2 - y3) + x2 * (y3 - y1) + x3 * (y1 - y2))
    if abs(d) < 1e-12:
        return [start, end]
    ux = ((x1**2 + y1**2) * (y2 - y3) + (x2**2 + y2**2) * (y3 - y1) + (x3**2 + y3**2) * (y1 - y2)) / d
    uy = ((x1**2 + y1**2) * (x3 - x2) + (x2**2 + y2**2) * (x1 - x3) + (x3**2 + y3**2) * (x2 - x1)) / d
    r = math.hypot(x1 - ux, y1 - uy)
    a1 = math.atan2(y1 - uy, x1 - ux)
    a2 = math.atan2(y2 - uy, x2 - ux)
    a3 = math.atan2(y3 - uy, x3 - ux)
    two_pi = 2 * math.pi
    ccw_total = (a3 - a1) % two_pi
    sweep = ccw_total if (a2 - a1) % two_pi <= ccw_total else -(two_pi - ccw_total)
    n = max(2, int(abs(sweep) * r / seg_len) + 1)
    return [(ux + r * math.cos(a1 + sweep * i / n), uy + r * math.sin(a1 + sweep * i / n))
            for i in range(n + 1)]


def _xy(node) -> Point:
    return float(node[1]), float(node[2])


def _layer(node) -> str | None:
    lay = sexpr.child(node, "layer")
    return str(lay[1]) if lay else None


def graphics(node, at=None, prefix: str = "gr_") -> Iterator[tuple[str | None, str, list[Point]]]:
    """Yield (layer, kind, polyline) for graphic primitives of a board or footprint."""
    tf = (lambda p: xform(at, p)) if at else (lambda p: p)
    for g in node:
        if not (isinstance(g, list) and g and isinstance(g[0], str) and g[0].startswith(prefix)):
            continue
        kind = g[0][len(prefix):]
        lay = _layer(g)
        if kind == "line":
            yield lay, kind, [tf(_xy(sexpr.child(g, "start"))), tf(_xy(sexpr.child(g, "end")))]
        elif kind == "arc":
            s, m, e = (_xy(sexpr.child(g, n)) for n in ("start", "mid", "end"))
            yield lay, kind, [tf(p) for p in arc_points(s, m, e)]
        elif kind == "circle":
            c, e = _xy(sexpr.child(g, "center")), _xy(sexpr.child(g, "end"))
            r = math.dist(c, e)
            n = max(24, int(2 * math.pi * r / 0.5))
            pts = [(c[0] + r * math.cos(2 * math.pi * i / n), c[1] + r * math.sin(2 * math.pi * i / n))
                   for i in range(n + 1)]
            yield lay, kind, [tf(p) for p in pts]
        elif kind == "rect":
            s, e = _xy(sexpr.child(g, "start")), _xy(sexpr.child(g, "end"))
            yield lay, kind, [tf(p) for p in (s, (e[0], s[1]), e, (s[0], e[1]), s)]
        elif kind == "poly":
            pts = [(float(p[1]), float(p[2])) for p in sexpr.child(g, "pts")
                   if isinstance(p, list) and p[0] == "xy"]
            yield lay, kind, [tf(p) for p in pts + pts[:1]]


@dataclass
class Pad:
    name: str
    kind: str          # thru_hole | np_thru_hole | smd
    pos: Point         # board coords
    local: Point       # footprint-local coords
    drill: float | None
    layers: list[str]


@dataclass
class Footprint:
    ref: str
    lib: str
    at: tuple[float, float, float]
    pads: list[Pad] = field(default_factory=list)
    gfx: list[tuple[str | None, str, list[Point]]] = field(default_factory=list)

    def to_board(self, pt: Point) -> Point:
        return xform(self.at, pt)


def _footprints(pcb) -> list[Footprint]:
    out = []
    for f in sexpr.children(pcb, "footprint"):
        props = {p[1]: p[2] for p in sexpr.children(f, "property")}
        a = sexpr.child(f, "at")
        at = (float(a[1]), float(a[2]), float(a[3]) if len(a) > 3 else 0.0)
        fp = Footprint(ref=str(props.get("Reference", "?")), lib=str(f[1]).split(":")[-1], at=at)
        for p in sexpr.children(f, "pad"):
            pat = sexpr.child(p, "at")
            local = (float(pat[1]), float(pat[2]))
            drill = sexpr.child(p, "drill")
            nums = [x for x in (drill[1:] if drill else []) if not isinstance(x, list) and x != "oval"]
            layers = sexpr.child(p, "layers")
            fp.pads.append(Pad(name=str(p[1]), kind=str(p[2]), pos=xform(at, local), local=local,
                               drill=float(nums[0]) if nums else None,
                               layers=[str(x) for x in layers[1:]] if layers else []))
        fp.gfx = list(graphics(f, at, "fp_"))
        out.append(fp)
    return out


@dataclass
class Board:
    tree: list
    footprints: list[Footprint]

    def fp(self, ref: str) -> Footprint:
        return next(f for f in self.footprints if f.ref == ref)

    def by_lib(self, prefix: str) -> list[Footprint]:
        return [f for f in self.footprints if f.lib.startswith(prefix)]

    def edge_polylines(self) -> list[list[Point]]:
        segs = [pts for lay, _k, pts in graphics(self.tree, None, "gr_") if lay == "Edge.Cuts"]
        for f in self.footprints:
            segs += [pts for lay, _k, pts in f.gfx if lay == "Edge.Cuts"]
        return segs


def load(path: str) -> Board:
    with open(path, encoding="utf-8") as fh:
        tree = sexpr.parse(fh.read())
    return Board(tree=tree, footprints=_footprints(tree))
