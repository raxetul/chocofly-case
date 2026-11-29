#!/usr/bin/env python3
"""Build the showcase PCB data (pads, parts, bumpers) for blender/build_blend.py.

    python3 tools/pcb_showcase.py --pcb vendor/chocofly/pcb/chocofly.kicad_pcb

Output: data/pcb_showcase.json. Every coordinate is in the PCB frame used by pcb_data.json:
top view, y up (KiCad y flipped), z = 0 at the PCB bottom face, z = pcb_t at the PCB top face.

  pads    : exposed copper (the solder surfaces) - exact shape, size, angle and side from KiCad
  parts   : component bodies. Underside = the case-design envelopes (pcb_data.json obstacles);
            top side = Choc switch housings, nice!nano + sockets, small switches (approximate)
  bumpers : PCB-side bumpers on the rib pads and centre posts, squeezed to rib_gap
  diodes  : the THT diodes as soldered on the real board (bottom side, see the board photo): a DO-35
            glass body between the two through-hole pads, a cathode band and the bent leads
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from kicadlib import board as kb  # noqa: E402
from kicadlib import sexpr  # noqa: E402

N_SAMPLES = 32          # points around each pad outline
CU_T = 0.04             # rendered copper/solder thickness (mm), slightly proud of the mask

# Top-side bodies. VERIFY THIS: heights are approximate (datasheet values not checked).
SWITCH_HOUSING = (15.0, 15.0, 2.8)          # Kailh Choc V1 housing above the PCB (keycap ghost starts at 3.2)
MCU_BOARD = (18.0, 33.0, 1.6, 3.5)          # nice!nano: w, l, t, height of its bottom above the PCB top
MCU_SOCKET_H = 3.5                          # low-profile header sockets
SMALL_PART_H = {"Switch_MSK-12C01-07": 1.5, "Switch_Reset_THT": 3.5, "EVQWGD001": 2.5}

# THT diode (1N4148, DO-35) lying flat on the PCB bottom. VERIFY THIS: body size is typical for DO-35
# (JEDEC DO-204AH: body about 1.5-2.0 mm diameter, 3.0-4.2 mm long); check the datasheet of the parts used.
DIODE_FP = "diode_TH_SMD"
DIODE_PADS = ((-7.1, 0.0), (0.0, 0.0))     # through-hole pads (footprint-local); pad 1 = cathode
DIODE_BODY = (1.9, 3.9)                    # diameter, length (mm)
DIODE_BAND = 0.6                           # cathode band width (mm)
DIODE_LEAD_R = 0.25


def read_scad(path: str) -> dict:
    out = {}
    for line in open(path, encoding="utf-8"):
        m = re.match(r"\s*(\w+)\s*=\s*([-\d.]+)\s*;", line)
        if m:
            out[m.group(1)] = float(m.group(2))
    return out


def top(p):                     # KiCad board coords (y down) -> PCB frame (y up)
    return [round(p[0], 4), round(-p[1], 4)]


def inside(shape: str, w: float, h: float, u: float, v: float) -> bool:
    if shape == "circle":
        return u * u + v * v <= (w / 2) ** 2
    if shape == "oval":
        r = min(w, h) / 2
        if w >= h:
            du = max(abs(u) - (w / 2 - r), 0.0)
            return du * du + v * v <= r * r
        dv = max(abs(v) - (h / 2 - r), 0.0)
        return u * u + dv * dv <= r * r
    return abs(u) <= w / 2 and abs(v) <= h / 2          # rect, roundrect, trapezoid (as rect)


def radial(shape, w, h):
    """Pad outline as N_SAMPLES radii (star-shaped about the pad centre)."""
    out = []
    for i in range(N_SAMPLES):
        a = 2 * math.pi * i / N_SAMPLES
        lo, hi = 0.0, max(w, h)
        for _ in range(30):
            mid = (lo + hi) / 2
            if inside(shape, w, h, mid * math.cos(a), mid * math.sin(a)):
                lo = mid
            else:
                hi = mid
        out.append((a, lo))
    return out


def pads(tree) -> list[dict]:
    result = []
    for f in sexpr.children(tree, "footprint"):
        fa = sexpr.child(f, "at")
        fat = (float(fa[1]), float(fa[2]), float(fa[3]) if len(fa) > 3 else 0.0)
        for p in sexpr.children(f, "pad"):
            kind, shape = str(p[2]), str(p[3])
            if kind == "np_thru_hole":
                continue                                   # bare hole, no copper
            pat = sexpr.child(p, "at")
            local = (float(pat[1]), float(pat[2]))
            ang = float(pat[3]) if len(pat) > 3 else 0.0   # absolute pad angle (KiCad 6+ files)
            size = sexpr.child(p, "size")
            w, h = float(size[1]), float(size[2])
            drill = sexpr.child(p, "drill")
            dnum = [x for x in (drill[1:] if drill else []) if not isinstance(x, list) and x != "oval"]
            dr = float(dnum[0]) / 2 if dnum else None
            layers = [str(x) for x in (sexpr.child(p, "layers") or [])[1:]]
            centre = kb.xform(fat, local)
            for side in ("F", "B"):
                cu = any(l in (f"{side}.Cu", "*.Cu", "F&B.Cu") for l in layers)
                mask = any(l in (f"{side}.Mask", "*.Mask") for l in layers)
                if not (cu and mask):
                    continue                               # copper under solder mask is not a solder surface
                pts, hole = [], []
                for a, r in radial(shape, w, h):
                    pts.append(top(kb.xform((centre[0], centre[1], ang), (r * math.cos(a), r * math.sin(a)))))
                    if dr:
                        hole.append(top(kb.xform((centre[0], centre[1], ang), (dr * math.cos(a), dr * math.sin(a)))))
                result.append({"side": side, "outer": pts, "inner": hole or None})
    return result


def rect(cx, cy, w, h, deg=0.0):
    """Rectangle in the PCB frame (y up), rotated deg counter-clockwise."""
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return [[round(cx + u * c - v * s, 4), round(cy + u * s + v * c, 4)]
            for u, v in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]


def hull(points):
    pts = sorted(set(map(tuple, points)))
    if len(pts) < 3:
        return [list(p) for p in pts]

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, up = [], []
    for p in pts:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(up) >= 2 and cross(up[-2], up[-1], p) <= 0:
            up.pop()
        up.append(p)
    return [list(p) for p in lo[:-1] + up[:-1]]


def parts(board, data, pcb_t) -> list[dict]:
    out = []
    # underside: the exact envelopes the case was designed around
    for name, ob in data["obstacles"].items():
        if name == "diode":
            continue                                # drawn as real diodes (see diodes())
        for poly in ob["polys"]:
            out.append({"name": name, "side": "B", "outer": poly, "z0": -ob["height"], "z1": 0.0})
    # top side
    for fp in board.by_lib("Kailh_socket"):
        x, y = top(fp.at[:2])
        out.append({"name": "choc_switch", "side": "F", "outer": rect(x, y, *SWITCH_HOUSING[:2], fp.at[2]),
                    "z0": pcb_t, "z1": pcb_t + SWITCH_HOUSING[2]})
    mcu = board.by_lib("ProMicro")[0]
    mx, my = top(mcu.at[:2])
    w, l, t, lift = MCU_BOARD
    out.append({"name": "nice_nano", "side": "F", "outer": rect(mx, my, w, l), "z0": pcb_t + lift,
                "z1": pcb_t + lift + t})
    pins = data["features"]["mcu_pins"]
    for px in sorted({p[0] for p in pins}):
        ys = [p[1] for p in pins if p[0] == px]
        out.append({"name": "mcu_socket", "side": "F",
                    "outer": rect(px, (min(ys) + max(ys)) / 2, 2.54, max(ys) - min(ys) + 2.54),
                    "z0": pcb_t, "z1": pcb_t + MCU_SOCKET_H})
    for fp in board.footprints:
        if fp.lib in SMALL_PART_H:
            pts = [top(p) for lay, _k, poly in fp.gfx if lay in ("F.Fab", "F.SilkS") for p in poly]
            if pts:
                out.append({"name": fp.lib, "side": "F", "outer": hull(pts), "z0": pcb_t,
                            "z1": pcb_t + SMALL_PART_H[fp.lib]})
    return out


def diodes(board) -> list[dict]:
    """Real diode shapes on the PCB bottom as cylinders: {name, a, b, r} with a/b = axis ends (x, y, z)."""
    out = []
    d, length = DIODE_BODY
    zc = -d / 2                                         # body touches the PCB bottom face
    for fp in board.by_lib(DIODE_FP):
        k, a = (np.array(top(kb.xform(fp.at, q))) for q in DIODE_PADS)
        u = (a - k) / np.linalg.norm(a - k)              # cathode -> anode
        mid = (k + a) / 2
        b0, b1 = mid - u * length / 2, mid + u * length / 2
        cyl = lambda name, p, q, r, z0=zc, z1=zc: {"name": name, "a": [*map(float, p), z0], "b": [*map(float, q), z1], "r": r}
        out += [cyl("diode_body", b0 + u * DIODE_BAND, b1, d / 2),
                cyl("diode_band", b0, b0 + u * DIODE_BAND, d / 2 + 0.02),
                cyl("diode_lead", k, b0, DIODE_LEAD_R), cyl("diode_lead", b1, a, DIODE_LEAD_R),
                cyl("diode_lead", k, k, DIODE_LEAD_R, zc, 0.0), cyl("diode_lead", a, a, DIODE_LEAD_R, zc, 0.0)]
    return out


def scad_points(path: str, names=("RIB_PADS", "CENTER_POSTS", "RISERS")) -> list[list[float]]:
    """[x, y, angle, drop] of every bumper - the same lists the SCAD file prints pads from."""
    text = open(path, encoding="utf-8").read()
    out = []
    for n in names:
        m = re.search(rf"^{n}\s*=\s*(\[.*?\]);\s*$", text, re.M)
        if m:
            out += [p + [None, 0.0] if len(p) == 2 else p + [0.0] * (4 - len(p)) for p in json.loads(m.group(1))]   # None = full round
    return out


def bumper_outline(p, d: float, half: bool) -> list[list[float]]:
    """Bumper footprint (mirrors pad_2d() without pad_rim): circle, or half disc whose
    straight edge runs through p and whose round side points to p[2] degrees."""
    x, y, ang = p[0], p[1], p[2]
    if not half or ang is None:
        return [[round(x + d / 2 * math.cos(t), 4), round(y + d / 2 * math.sin(t), 4)]
                for t in (2 * math.pi * i / N_SAMPLES for i in range(N_SAMPLES))]
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    local = [(d / 2 * math.cos(t), d / 2 * math.sin(t))
             for t in (math.pi * (i / N_SAMPLES - 0.5) for i in range(N_SAMPLES + 1))]
    return [[round(x + u * c - v * s, 4), round(y + u * s + v * c, 4)] for u, v in local]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pcb", default=os.path.join(ROOT, "vendor", "chocofly", "pcb", "chocofly.kicad_pcb"))
    ap.add_argument("--out", default=os.path.join(ROOT, "data", "pcb_showcase.json"))
    a = ap.parse_args()
    data = json.load(open(os.path.join(ROOT, "data", "pcb_data.json"), encoding="utf-8"))
    p = read_scad(os.path.join(ROOT, "scad", "chocofly_case.scad"))
    pcb_t, rib_gap = p["pcb_t"], p["pcb_bumper_h"] - p["pcb_bumper_preload"]
    with open(a.pcb, encoding="utf-8") as fh:
        tree = sexpr.parse(fh.read())
    brd = kb.Board(tree=tree, footprints=kb._footprints(tree))
    half = bool(re.search(r"^pcb_bumper_half\s*=\s*true", open(
        os.path.join(ROOT, "scad", "chocofly_case.scad"), encoding="utf-8").read(), re.M))
    pts = scad_points(os.path.join(ROOT, "scad", "chocofly_pcb_data.scad"))
    bumpers = [{"outer": bumper_outline(q, p["pcb_bumper_d"], half), "z0": -(rib_gap + q[3]), "z1": -q[3]}
               for q in pts]
    out = {
        "source": os.path.basename(a.pcb),
        "pcb_t": pcb_t, "cu_t": CU_T,
        "pads": pads(tree),
        "parts": parts(brd, data, pcb_t),
        "bumpers": {"d": p["pcb_bumper_d"], "h": rib_gap, "half": half, "items": bumpers},
        "diodes": diodes(brd),
    }
    with open(a.out, "w", encoding="utf-8") as fh:
        json.dump(out, fh, separators=(",", ":"))
    sides = {s: sum(1 for q in out["pads"] if q["side"] == s) for s in "FB"}
    print(f"{os.path.relpath(a.out, ROOT)}: pads F={sides['F']} B={sides['B']} "
          f"parts={len(out['parts'])} bumpers={len(bumpers)} (h {rib_gap:.2f} mm) "
          f"diodes={sum(c['name'] == 'diode_body' for c in out['diodes'])}")


if __name__ == "__main__":
    main()
