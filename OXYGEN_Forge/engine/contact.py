"""Seating / furniture contact. A seated character is placed from the seat it uses, never by hand.

Characters are 2.5D billboards, so the billboard goes on the seat's FRONT edge (nothing can slice
through the body; the backrest stays behind) and the pelvis rests on the seat surface.
"""
# kind: (seat height, depth, width) in metres
KINDS = {"chair": (.46, .44, .46), "office_chair": (.48, .50, .50), "restaurant": (.46, .44, .46),
         "sofa": (.44, .70, 1.8), "bench": (.45, .42, 1.4), "booth": (.46, .55, 1.2),
         "bar_stool": (.76, .34, .34), "vehicle": (.52, .60, .75)}
PELVIS = .05   # pelvis centre above the seat surface (m)
CLEAR = .04    # billboard clearance in front of the seat edge (m)

def seat(kind, x, z, top=None, depth=None, width=None, face=1):
    h, d, w = KINDS[kind]
    return dict(kind=kind, x=x, z=z, top=top or h, d=depth or d, w=width or w, face=face)

def find(seats, x, z):
    near = [s for s in seats if abs(x - s["x"]) <= s["w"] / 2 + .3 and abs(z - s["z"]) <= .75]
    return min(near, key=lambda s: abs(x - s["x"]) + abs(z - s["z"]), default=None)

def resolve(cast, seats):
    """Returns (cast with seated actors placed, chairs to spawn where the set has no seat)."""
    out, spawn, taken = {}, [], []
    for cid, a in cast.items():
        a = dict(a)
        if a["action"].startswith("sit"):
            s = find([q for q in seats if q not in taken], a["x"], a["z"])
            if s is None:   # never sit on air
                s = seat(a.get("seat", "chair"), a["x"], a["z"] - KINDS["chair"][1] / 2 - CLEAR)
                spawn.append(s)
            else:
                taken.append(s)
            half = max(0.0, (s["w"] - .55) / 2)
            a["x"] = min(max(a["x"], s["x"] - half), s["x"] + half)
            a["z"] = s["z"] + s["face"] * (s["d"] / 2 + CLEAR)
            a["seat_top"] = s["top"]
        out[cid] = a
    return out, spawn

def free_seats(seats, taken):
    """Seated positions (x, z, seat_top) of seats nobody uses."""
    out = []
    for s in seats:
        z = s["z"] + s["face"] * (s["d"] / 2 + CLEAR)
        if all(abs(x - s["x"]) > s["w"] * .6 or abs(q - z) > .5 for x, q in taken):
            out.append((s["x"], z, s["top"]))
    return out
