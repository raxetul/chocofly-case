"""Chain Edge.Cuts primitives into closed loops (board outline + internal cut-outs)."""
from __future__ import annotations

import math

Point = tuple[float, float]


def signed_area(poly: list[Point]) -> float:
    n = len(poly)
    return 0.5 * sum(poly[i][0] * poly[(i + 1) % n][1] - poly[(i + 1) % n][0] * poly[i][1] for i in range(n))


def chain(polylines: list[list[Point]], tol: float = 0.02) -> list[list[Point]]:
    """Join open polylines end-to-end; returns closed loops sorted by area (largest first)."""
    closed, opens = [], []
    for s in polylines:
        s = list(s)
        (closed if len(s) > 3 and math.dist(s[0], s[-1]) < tol else opens).append(s)
    loops = [s[:-1] for s in closed]
    while opens:
        cur = opens.pop(0)
        while math.dist(cur[0], cur[-1]) >= tol:
            for i, s in enumerate(opens):
                if math.dist(cur[-1], s[0]) < tol:
                    cur = cur + s[1:]
                elif math.dist(cur[-1], s[-1]) < tol:
                    cur = cur + s[::-1][1:]
                elif math.dist(cur[0], s[-1]) < tol:
                    cur = s[:-1] + cur
                elif math.dist(cur[0], s[0]) < tol:
                    cur = s[::-1][:-1] + cur
                else:
                    continue
                opens.pop(i)
                break
            else:
                raise ValueError(f"Edge.Cuts chain is open near {cur[-1]}")
        loops.append(cur[:-1])
    return sorted(loops, key=lambda lp: -abs(signed_area(lp)))
