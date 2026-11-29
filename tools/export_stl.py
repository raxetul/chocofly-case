#!/usr/bin/env python3
"""Export print STLs (+ reference meshes) from scad/chocofly_case.scad for one or more tilt angles.

    python3 tools/export_stl.py --tilt 5 8 10 15 [--openscad /path/to/openscad]

Output: stl/<tilt>deg/<part>_<tilt>deg.stl (test coupons in stl/<tilt>deg/test/).
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCAD = os.path.join(ROOT, "scad", "chocofly_case.scad")
PARTS = {  # part name in scad -> output file stem
    "left": "chocofly_case_left",
    "right": "chocofly_case_right",
    "clip_test": "clip_test_coupon",
    "trial_cut": "trial_cut",
    "pcb_ghost": "reference_pcb_ghost",
    "keycaps_ghost": "reference_keycaps",
    "battery_ghost": "reference_battery",
}


TEST_PARTS = ("clip_test", "trial_cut")   # test coupons go to <out>/<tilt>deg/test/


def export(openscad: str, part: str, tilt: float, out_dir: str, extra: list[str]) -> tuple[str, str]:
    out_dir = os.path.join(out_dir, f"{tilt:g}deg", "test" if part in TEST_PARTS else "")
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, f"{PARTS[part]}_{tilt:g}deg.stl")
    cmd = [openscad, "--export-format", "binstl", "-o", out,
           "-D", f'part="{part}"', "-D", f"tilt={tilt}", *extra, SCAD]
    t = time.time()
    res = subprocess.run(cmd, capture_output=True, text=True)
    log = res.stdout + res.stderr
    if res.returncode != 0 or not os.path.exists(out):
        sys.exit(f"openscad failed for {part} @ {tilt}:\n{log}")
    echo = "\n".join(l for l in log.splitlines() if l.startswith("ECHO") or "WARNING" in l)
    if "WARNING:" in echo and part in ("left", "right"):
        sys.exit(f"design check failed for {part} @ {tilt} deg:\n{echo}")
    print(f"{os.path.basename(out):<42} {time.time() - t:5.1f}s")
    return out, echo


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tilt", type=float, nargs="+", default=[5.0])
    ap.add_argument("--out", default=os.path.join(ROOT, "stl"), help="root folder; files go to <out>/<tilt>deg/")
    ap.add_argument("--openscad", default="openscad")
    ap.add_argument("-D", dest="defines", action="append", default=[], help="extra OpenSCAD -D overrides")
    ap.add_argument("--part", nargs="+", choices=list(PARTS), default=[p for p in PARTS if p not in TEST_PARTS],
                    help="parts to export (default: the case halves + reference meshes; test coupons only on request)")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    extra = [x for d in a.defines for x in ("-D", d)]
    for tilt in a.tilt:
        for part in a.part:
            _, echo = export(a.openscad, part, tilt, a.out, extra)
            if part == "left" and echo:
                print("   ", echo.replace("\n", "\n    "))


if __name__ == "__main__":
    main()
