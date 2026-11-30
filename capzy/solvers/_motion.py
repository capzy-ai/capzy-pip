"""Internal: human-like mouse motion for the browser solvers.

Captcha widgets score the pointer path, not just where it ends. A straight,
constant-speed drag or an instant click is rejected, so every gesture here
eases in and out, wobbles slightly, and never teleports.
"""

from __future__ import annotations

import math
import random
from typing import Optional

from capzy.solvers._flow import Down, Eval, Move, Path, Sleep, Up


def drag_points(sx: float, sy: float, distance: float) -> list[tuple[float, float, float]]:
    """Eased path from (sx, sy) to (sx + distance, sy): slow start, fast middle,
    slow finish, a small overshoot, then a settle that ends exactly on target.
    Returns ``(x, y, pause_seconds)`` points."""
    pts: list[tuple[float, float, float]] = []
    sign = 1 if distance >= 0 else -1
    overshoot = random.uniform(3, 8) * sign if abs(distance) > 12 else 0.0
    total = distance + overshoot
    steps = random.randint(26, 38)
    p1, p2 = random.uniform(0.2, 0.4), random.uniform(0.6, 0.85)
    for i in range(1, steps + 1):
        t = i / steps
        ease = 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t ** 2 * p2 + t ** 3
        x = sx + total * ease + random.uniform(-0.5, 0.5)
        y = sy + random.uniform(-1.0, 1.0)
        slow = t < 0.2 or t > 0.85
        pts.append((x, y, 0.016 * (random.uniform(1.4, 2.2) if slow else random.uniform(0.6, 1.1))))
    if overshoot:
        n = random.randint(3, 5)
        for i in range(1, n + 1):
            pts.append((sx + distance + overshoot * (1 - i / n),
                        sy + random.uniform(-0.4, 0.4), random.uniform(0.03, 0.06)))
    pts.append((sx + distance, sy, random.uniform(0.12, 0.22)))
    return pts


def approach_points(x: float, y: float) -> list[tuple[float, float, float]]:
    """Curved, decelerating approach into (x, y) from a random nearby point,
    ending with a short hover. Use before clicking."""
    ang = random.uniform(0, 2 * math.pi)
    dist = random.uniform(60, 140)
    sx, sy = x + dist * math.cos(ang), y + dist * math.sin(ang)
    mx = (sx + x) / 2 + random.uniform(-25, 25)
    my = (sy + y) / 2 + random.uniform(-25, 25)
    steps = random.randint(16, 26)
    pts: list[tuple[float, float, float]] = [(sx, sy, 0.01)]
    for i in range(1, steps + 1):
        t = i / steps
        e = t * t * (3 - 2 * t)
        u = 1 - e
        px = u * u * sx + 2 * u * e * mx + e * e * x + random.uniform(-1.0, 1.0)
        py = u * u * sy + 2 * u * e * my + e * e * y + random.uniform(-1.0, 1.0)
        pts.append((px, py, random.uniform(0.008, 0.02) * (1.6 if (t < 0.2 or t > 0.85) else 1.0)))
    pts.append((x + random.uniform(-1, 1), y + random.uniform(-1, 1), random.uniform(0.08, 0.18)))
    return pts


def click(x: float, y: float):
    """Flow: approach (x, y) naturally, then press and release."""
    yield Path(tuple(approach_points(x, y)))
    yield Down()
    yield Sleep(random.uniform(0.05, 0.11))
    yield Up()


def open_loop_drag(sx: float, sy: float, distance: float):
    """Flow: press at (sx, sy), drag ``distance`` px along x, release."""
    yield Move(sx, sy)
    yield Sleep(random.uniform(0.15, 0.3))
    yield Down()
    yield Sleep(random.uniform(0.1, 0.18))
    yield Path(tuple(drag_points(sx, sy, distance)))
    yield Up()


def servo_drag(sx: float, sy: float, *, read_js: str, read_arg, start: float,
               target: float, max_offset: float):
    """Flow: closed-loop drag. Press the handle at (sx, sy), slide while reading
    the moving element's real position with ``read_js`` (returns ``{"x": n}`` or
    null, in the same units as ``start``/``target``), and release when it sits on
    ``target``. Independent of how the widget gears the handle to the piece.

    Returns ``(final_position, handle_offset)``.
    """
    target = max(start + 1.0, float(target))
    yield Move(sx, sy)
    yield Sleep(random.uniform(0.15, 0.3))
    yield Down()
    yield Sleep(random.uniform(0.12, 0.2))

    off = 0.0
    pos_est = start
    best = (float("inf"), 0.0, None)  # (|error|, offset, position)
    last: Optional[float] = None
    stalls = lost = steps = 0
    prev = start
    while off <= max_offset and steps < 120:
        steps += 1
        remaining = max(0.5, target - pos_est)
        min_step = 1.0 if remaining < 8 else 2.0
        step = min(max(min_step, remaining * 0.18), 11.0) * random.uniform(0.85, 1.15)
        frm, off = off, min(max_offset, off + step)
        yield Path(((sx + frm + (off - frm) * 0.5, sy + random.uniform(-1, 1), 0.012),
                    (sx + off, sy + random.uniform(-1, 1), 0.012)))
        yield Sleep((0.035 if remaining < 25 else 0.02) * random.uniform(0.8, 1.3))
        try:
            got = yield Eval(read_js, read_arg)
        except Exception:
            got = None
        if got and got.get("x") is not None:
            p = float(got["x"])
            last = pos_est = p
            lost = 0
            err = abs(p - target)
            if err < best[0]:
                best = (err, off, p)
            stalls = stalls + 1 if abs(p - prev) < 0.75 else 0
            prev = p
            if p >= target or stalls >= 8:
                break
        else:
            lost += 1
            if lost >= 6:
                break
        if off >= max_offset:
            break

    # Ease back to the offset that came closest, then correct the last few px.
    goal = best[1]
    for k in range(1, 5):
        yield Move(sx + off + (goal - off) * (k / 4), sy + random.uniform(-0.4, 0.4))
        yield Sleep(random.uniform(0.03, 0.06))
    gear = (best[2] - start) / best[1] if best[2] is not None and best[1] > 4 else 1.0
    gear = gear if gear > 0.2 else 1.0
    for _ in range(4):
        yield Sleep(0.05)
        try:
            got = yield Eval(read_js, read_arg)
        except Exception:
            got = None
        if not (got and got.get("x") is not None):
            break
        last = float(got["x"])
        err = target - last
        if abs(err) <= 1.5:
            break
        goal = max(0.0, min(max_offset, goal + max(-6.0, min(6.0, err / gear))))
        yield Move(sx + goal, sy + random.uniform(-0.3, 0.3))
    yield Sleep(random.uniform(0.2, 0.4))
    yield Up()
    return (last if last is not None else best[2]), goal
