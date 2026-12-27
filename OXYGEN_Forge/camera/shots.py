"""Shot interpolation. A shot: {"from": [pos, target, lens], "to": [...]}; type is descriptive."""
def camera_at(shot, t):
    u = min(1, max(0, (t - shot["start"]) / max(1e-6, shot["end"] - shot["start"])))
    if shot.get("type") == "push_in_fast":
        u = min(1, u * 3)
    u = u * u * (3 - 2 * u)
    a, b = shot["from"], shot.get("to", shot["from"])
    lerp = lambda p, q: [x + (y - x) * u for x, y in zip(p, q)]
    return lerp(a[0], b[0]), lerp(a[1], b[1]), a[2] + (b[2] - a[2]) * u
