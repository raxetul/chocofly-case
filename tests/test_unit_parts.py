"""Unit tests on each exported print part (UT-15..UT-21)."""
from __future__ import annotations

import math

import numpy as np
import pytest

from conftest import TILT, X2D_BED


@pytest.fixture(params=["left", "right"])          # test coupons are exported on request only
def part(request):
    return request.getfixturevalue(request.param)      # lazy: a missing trial_cut STL skips only its cases


def test_ut15_part_is_single_watertight_body(part):
    assert part.is_watertight
    assert part.is_winding_consistent
    assert len(part.split(only_watertight=True)) == 1
    assert part.volume > 0


def test_ut16_part_fits_x2d_bed(part):
    ext = part.bounds[1] - part.bounds[0]
    assert ext[0] <= X2D_BED[0] - 10 and ext[1] <= X2D_BED[1] - 10, ext
    assert ext[2] <= X2D_BED[2]


def test_ut17_part_sits_flat_on_the_bed(part):
    """Print orientation: base at z=0 and most of the footprint touches the bed."""
    assert part.bounds[0][2] == pytest.approx(0.0, abs=1e-6)
    down = part.face_normals[:, 2] < -0.999
    on_bed = down & (np.abs(part.triangles_center[:, 2]) < 1e-3)
    footprint = part.area_faces[on_bed].sum()
    projected = part.area_faces[part.face_normals[:, 2] > 0.5].sum()     # rough plan area
    assert footprint > 0.5 * projected


def test_ut18_no_support_needed(part):
    """Downward-facing surfaces above the bed must be small (lips, foot-recess bridges only)."""
    n = part.face_normals
    z = part.triangles_center[:, 2]
    overhang = (n[:, 2] < -0.7) & (z > 0.05)
    recess_bridges = overhang & (z < 0.8)          # ceilings of the 0.6 mm desk-foot recesses
    other = overhang & ~recess_bridges
    assert part.area_faces[other].sum() < 150.0, part.area_faces[other].sum()


def test_ut19_left_right_mass_budget(left, right):
    """PETG ~1.27 g/cm3 — keep each half light (sanity check against accidental solids)."""
    for m in (left, right):
        grams = m.volume / 1000 * 1.27
        assert 30 < grams < 120, grams


def test_ut20_front_is_slim(left, right, params, frame):
    """Front tip: floor + clearance + PCB (~6.2 mm); the wall top never rises above the PCB top face."""
    expected = params["floor_t"] + params["front_clear"] + params["pcb_t"] * math.cos(math.radians(TILT))
    for m in (left, right):
        front = m.vertices[m.vertices[:, 1] < m.bounds[0][1] + 3.0]
        above = front[:, 2] - np.array([frame.plane_z(y, params["pcb_t"]) for y in front[:, 1]])
        assert above.max() <= 0.02                              # flush with the PCB top face
        assert front[:, 2].max() <= expected + 0.05             # no taller than the stack-up


def test_ut21_measured_tilt_matches_parameter(left, right, frame, params):
    """Fit a plane to the wall-top vertices (PCB top plane) and compare its slope."""
    pts = []
    for m in (left, right):
        v = m.vertices
        z_expect = np.array([frame.plane_z(y, params["pcb_t"]) for y in v[:, 1]])
        pts.append(v[np.abs(v[:, 2] - z_expect) < 0.02])
    p = np.vstack(pts)
    A = np.c_[p[:, 1], np.ones(len(p))]
    slope = np.linalg.lstsq(A, p[:, 2], rcond=None)[0][0]
    assert len(p) > 50
    assert math.degrees(math.atan(slope)) == pytest.approx(TILT, abs=0.05)
