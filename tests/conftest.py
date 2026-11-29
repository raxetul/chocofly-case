"""Shared fixtures for the Chocofly case test-suite.

Environment:
    CHOCOFLY_TILT   tilt of the STL set under test (default 5)      -> stl/<tilt>deg/*_<tilt>deg.stl
    CHOCOFLY_PCB    path to chocofly.kicad_pcb (v3.0)               -> KiCad unit tests
    CHOCOFLY_GERBER path to chocofly_v3_0_pcb.zip (gerbers+drill)   -> drill cross-check
Tests needing a missing input are skipped, never silently passed.
"""
from __future__ import annotations

import json
import math
import os
import re
import sys

import numpy as np
import pytest
import trimesh
from shapely.geometry import Point, Polygon

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

TILT = float(os.environ.get("CHOCOFLY_TILT", "5"))
VENDOR = os.path.join(ROOT, "vendor", "chocofly")
PCB_PATH = os.environ.get("CHOCOFLY_PCB", os.path.join(VENDOR, "pcb", "chocofly.kicad_pcb"))
GERBER_ZIP = os.environ.get("CHOCOFLY_GERBER", os.path.join(VENDOR, "pcb", "chocofly_v3_0_pcb.zip"))
X2D_BED = (256.0, 256.0, 256.0)      # Bambu Lab X2D, single-nozzle build volume
PETG_SNAP_STRAIN = 0.025             # allowable strain for repeated PETG snap fits (conservative)
PLA_SNAP_STRAIN = 0.015              # PLA (more brittle): estimate, VERIFY against the filament TDS elongation at yield


# ------------------------------------------------------------------ SCAD parameters (single source)
_ASSIGN = re.compile(r"^\s*([a-z_][a-z0-9_]*)\s*=\s*([^;]+);", re.I)


def read_scad_params(path: str) -> dict:
    """Read top-level numeric / vector / bool customizer values from the SCAD file."""
    out = {}
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if line.startswith("/* [Hidden] */"):
                break
            m = _ASSIGN.match(line)
            if not m:
                continue
            name, val = m.group(1), m.group(2).strip()
            try:
                out[name] = json.loads(val.replace("true", "true").replace("false", "false"))
            except json.JSONDecodeError:
                out[name] = val.strip('"')
    return out


class Frame:
    """PCB frame <-> desk frame for a given tilt (mirrors pcb_frame() in the SCAD file)."""

    def __init__(self, p: dict, front_y: float, tilt: float):
        self.t = math.radians(tilt)
        self.ct, self.st = math.cos(self.t), math.sin(self.t)
        self.yf = front_y
        self.z0 = p["floor_t"] + p["front_clear"]

    def to_desk(self, x, y, zp):
        return np.array([x, self.yf + (y - self.yf) * self.ct - zp * self.st,
                         self.z0 + (y - self.yf) * self.st + zp * self.ct])

    def matrix(self) -> np.ndarray:
        """4x4 transform PCB frame -> desk frame."""
        T1 = trimesh.transformations.translation_matrix([0, -self.yf, 0])
        R = trimesh.transformations.rotation_matrix(self.t, [1, 0, 0])
        T2 = trimesh.transformations.translation_matrix([0, self.yf, self.z0])
        return T2 @ R @ T1

    def plane_z(self, y_plan, zp):
        return self.z0 + (y_plan - self.yf) * math.tan(self.t) + zp / self.ct


def extrude(poly: Polygon, z0: float, z1: float) -> trimesh.Trimesh:
    m = trimesh.creation.extrude_polygon(poly, z1 - z0)
    m.apply_translation([0, 0, z0])
    return m


def bumpers(data: dict, left_only: bool = False, side: str | None = None) -> list:
    """All PCB-side bumpers as (x, y, angle, drop).

    angle None = round, else half disc with the round side towards angle (deg); drop = height of the part
    the bumper rests on (0 = bare PCB). side "L"/"R" filters by x sign (left_only = rib pads of the left half).
    """
    def lists(key):
        pts = data.get(key, [])
        return zip(pts, data.get(key[:-1] + "_angle", [None] * len(pts)), data.get(key[:-1] + "_drop", [0.0] * len(pts)))
    out = []
    for r in data["ribs"]:
        if left_only and not r["name"].startswith("L:"):
            continue
        n = len(r["pads"])
        out += [(x, y, a, h) for (x, y), a, h in zip(r["pads"], r.get("pad_angle", [None] * n), r.get("pad_drop", [0.0] * n))]
    if not left_only:
        for key in ("center_posts", "risers"):
            out += [(x, y, a, h) for (x, y), a, h in lists(key)]
    if side:
        out = [b for b in out if (b[0] < 0) == (side == "L")]
    return out


def bumper_shape(b, r: float) -> Polygon:
    x, y, a = b[:3]
    if a is None:
        return Point(x, y).buffer(r)
    a0 = math.radians(a)
    return Polygon([(x + r * math.cos(a0 + t), y + r * math.sin(a0 + t)) for t in np.linspace(-math.pi / 2, math.pi / 2, 33)])


def bumper_probe(b, r: float) -> tuple:
    """A point well inside the bumper (a half disc's centre point lies on its straight edge)."""
    x, y, a = b[:3]
    if a is None:
        return (x - r / 2, y) if abs(x) < 1e-6 else (x, y)   # a post on the centre line: probe its left part
    return x + r / 2 * math.cos(math.radians(a)), y + r / 2 * math.sin(math.radians(a))


TEST_PARTS = ("clip_test_coupon", "trial_cut")   # test coupons live in stl/<tilt>deg/test/


def stl(name: str) -> str:
    sub = "test" if name in TEST_PARTS else ""
    return os.path.join(ROOT, "stl", f"{TILT:g}deg", sub, f"{name}_{TILT:g}deg.stl")


# ------------------------------------------------------------------ fixtures
@pytest.fixture(scope="session")
def data() -> dict:
    with open(os.path.join(ROOT, "data", "pcb_data.json"), encoding="utf-8") as fh:
        return json.load(fh)


@pytest.fixture(scope="session")
def params() -> dict:
    p = read_scad_params(os.path.join(ROOT, "scad", "chocofly_case.scad"))
    p["tilt"] = TILT
    p["rib_gap"] = p["pcb_bumper_h"] - p["pcb_bumper_preload"]
    return p


@pytest.fixture(scope="session")
def frame(params, data) -> Frame:
    return Frame(params, data["features"]["front_y"], TILT)


def _load(name):
    path = stl(name)
    if not os.path.exists(path):
        pytest.skip(f"missing {path} — run tools/export_stl.py --tilt {TILT:g}")
    return trimesh.load(path, force="mesh")


@pytest.fixture(scope="session")
def left():
    return _load("chocofly_case_left")


@pytest.fixture(scope="session")
def right():
    return _load("chocofly_case_right")


@pytest.fixture(scope="session")
def coupon():
    return _load("clip_test_coupon")


@pytest.fixture(scope="session")
def trial():
    return _load("trial_cut")


@pytest.fixture(scope="session")
def case(left, right) -> trimesh.Trimesh:
    return trimesh.util.concatenate([left, right])


@pytest.fixture(scope="session")
def pcb_solid(data, params, frame) -> trimesh.Trimesh:
    """The PCB as a solid in desk coordinates (outline minus cut-outs, pcb_t thick, tilted)."""
    poly = Polygon(data["outline"], [c for c in data["cutouts"]])
    m = extrude(poly.buffer(0), 0.0, params["pcb_t"])
    m.apply_transform(frame.matrix())
    return m


@pytest.fixture(scope="session")
def parts_envelope(data, params, frame) -> dict:
    """Underside part envelopes (socket, diode, ...) as tilted solids: name -> mesh."""
    out = {}
    for name, o in data["obstacles"].items():
        meshes = [extrude(Polygon(p).buffer(0), -o["height"], 0.0) for p in o["polys"] if len(p) >= 3]
        m = trimesh.util.concatenate(meshes)
        m.apply_transform(frame.matrix())
        out[name] = m
    return out


def boolean_volume(a: trimesh.Trimesh, b: trimesh.Trimesh) -> float:
    """Volume of a ∩ b using the manifold engine (mm^3)."""
    inter = trimesh.boolean.intersection([a, b], engine="manifold")
    return 0.0 if inter.is_empty else float(inter.volume)
