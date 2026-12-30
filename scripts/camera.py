"""Sample continuous camera moves on the output frame grid. No third-party dependencies."""
import math


def zoom_track(frames, moves, cuts=(), *, ramp=0.2, limit=0.3):
    """Return percentages and flagged direct cuts. Moves use [start, stop)."""
    if not 0 < ramp <= 0.5 or frames < 1 or not 0 <= limit:
        raise ValueError("Invalid ramp, frame count or cut limit")
    values = [100.0] * frames
    previous = 0
    def ease(t):
        return (t - ramp * math.sin(math.pi * t / ramp) / math.pi) / 2
    for start, stop, low, high in moves:
        if not previous <= start < stop <= frames:
            raise ValueError("Moves must be ordered, disjoint and inside the timeline")
        if not all(math.isfinite(z) and z >= 100 for z in (low, high)):
            raise ValueError("Use percentages relative to the filled base frame")
        if stop == start + 1 and low != high:
            raise ValueError("A single frame can only hold")
        for f in range(start, stop):
            t = (f - start) / max(1, stop - start - 1)
            u = ease(t) if t < ramp else 1-ramp-ease(1-t) if t > 1-ramp else t-ramp/2
            values[f] = low + (high - low) * u / (1-ramp)
        previous = stop
    flags = {}
    for f in cuts:
        if not 0 < f < frames:
            raise ValueError("A cut must have a preceding frame")
        delta = abs(values[f] - values[f-1])
        if delta > limit + 1e-9:
            flags[f] = delta
    return values, flags


def affine(percent, anchor):
    """Source-to-output matrix for a fixed anchor in upright base-frame pixels."""
    x, y = anchor
    s = percent / 100
    return ((s, 0, x*(1-s)), (0, s, y*(1-s)))

def sample_plan(plan, *, limit=0.3):
    """Sample a derived plan. Visible gaps are never implicit 100% holds."""
    camera = plan['camera']
    frames = plan['total']
    if camera['frames'] != frames:
        raise ValueError('Camera length mismatch')
    values, flags = zoom_track(frames, camera['moves'], camera['cuts'], limit=limit)
    for start, stop in camera['visible']:
        cursor = start
        for a, b, *_ in camera['moves']:
            if a <= cursor < b:
                cursor = b
        if cursor < stop:
            raise ValueError(f'Visible camera gap at {cursor}')
    return values, flags


if __name__ == '__main__':
    import json
    import sys
    from pathlib import Path
    plan = json.loads(Path(sys.argv[1]).read_text(encoding='utf-8-sig'))
    values, flags = sample_plan(plan)
    print(json.dumps({'frames': len(values), 'flaggedCuts': flags, 'percent': values}))
    if flags:
        sys.exit(2)
