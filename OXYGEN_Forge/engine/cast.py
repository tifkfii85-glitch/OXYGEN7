"""Character designs. MC is the approved design: bald, head #EAF5F8, eyes #260A68 (see characters/base_character)."""
def C(id, height, top, **kw):
    return dict(id=id, height=height, top=top, **kw)

# MC outfit, locked to the approved character reference sheet: near-black navy hoodie and trousers,
# violet edges, cyan drawstrings, blue sneakers with white toe/sole and cyan laces. No hair.
MC_OUTFIT = dict(top="#17123A", trim="#6A1EF0", string="#00BDF5", pants="#141033",
                 shoe="#1D4FD0", sneaker="#00BDF5", sparkle=True)

CAST = {
    "mc": C("mc", 1.70, kind="hoodie", **MC_OUTFIT),
    "maya": C("maya", 1.64, "#E65F8E", kind="apron", apron="#1E6F5C", hair="ponytail", hair_color="#8A4A2B", pants="#2E3A67", build=.92),
    "minus": C("minus", 1.78, "#3D4152", kind="suit", tie="#D9A52B", hair="slick", hair_color="#23202E", pants="#343748", build=1.05, shoe="#3A2A22"),
    "dalton": C("dalton", 1.76, "#1F6F8B", kind="suit", tie="#F0B429", hair="slick", hair_color="#C9892F", pants="#205A72", build=1.12, shoe="#5A3520"),
    "priya": C("priya", 1.62, "#F2A33A", kind="sweater", hair="long", hair_color="#1F1A2E", pants="#3B3560", build=.9),
    "hargrove": C("hargrove", 1.74, "#6B4F3A", kind="suit", tie="#2D6A4F", hair="grey", hair_color="#F1F1F6", mustache="#E8E8F0", glasses="#5A3A20", pants="#4A3B30", build=1.2, legs=.92, shoe="#3A2A22"),
    "jess": C("jess", 1.66, "#C8324B", kind="dress", hair="long", hair_color="#C9712F", pants="#EAF5F8", build=.9, shoe="#8E1F35"),
    "oldman": C("oldman", 1.66, "#4F7A52", kind="sweater", hair="grey", hair_color="#FFFFFF", glasses="#6A4A2A", mustache="#FFFFFF", pants="#6B5E4E", shoe="#5A3520"),
    "lady": C("lady", 1.55, "#7E57A8", kind="sweater", hair="bun", hair_color="#D9D9E4", glasses="#7A2E5A", pants="#4D4570", legs=.85),
    "stranger": C("stranger", 1.72, "#7A6A55", kind="torn", cap="#4E5A44", beard="#8D8478", pants="#4C4438", shoe="#5B4A3C"),
    "voss": C("voss", 1.86, "#1B1B28", kind="coat", hair="slick", hair_color="#BFC3D4", pants="#181824", build=1.1, legs=1.08, shoe="#101018"),
    "father": C("father", 1.76, "#2F4C7A", kind="suit", tie="#8FB8DE", hair="short", hair_color="#5A3A2A", beard="#5A3A2A", pants="#28406A", shoe="#3A2A22"),
    "hale": C("hale", 1.72, "#7C7F8E", kind="suit", tie="#6D3B8C", hair="flat", hair_color="#4A3426", glasses="#222233", pants="#666A79", build=1.15, shoe="#2A2A33"),
    "driver": C("driver", 1.72, "#C47B2B", kind="sweater", cap="#2D2D45", mustache="#3A2A22", pants="#30304A", build=1.1),
    "guard": C("guard", 1.82, "#232B4A", kind="suit", tie="#111111", cap="#232B4A", pants="#1D2440", build=1.2, shoe="#111118"),
    "coatman": C("coatman", 1.82, "#8C93A3", kind="coat", hair="short", hair_color="#DADDE8", pants="#3A3F52", shoe="#22222C"),
}
_HAIR = ["short", "long", "bob", "bun", "curly", "flat", "slick", "ponytail"]
_HC = ["#2A1E18", "#6B3A24", "#B5762E", "#1C1A2A", "#8C3B22", "#C9A45C"]
_TOP = ["#2E8B77", "#C2543D", "#8454A8", "#3A68B8", "#C99A2E", "#A23E62", "#5C7A3A", "#4B5872"]
for i in range(16):  # background people: varied age, size, hair, clothes
    CAST[f"x{i}"] = C(f"x{i}", [1.72, 1.6, 1.8, 1.5, 1.66, 1.76][i % 6], _TOP[i % 8], kind=["sweater", "suit", "hoodie", "coat"][(i // 2) % 4],
                      hair=_HAIR[(i * 3) % 8], hair_color=_HC[i % 6], build=[1, .9, 1.15, .85][i % 4], pants=["#2E3252", "#4A4038", "#25204A"][i % 3],
                      glasses="#2A2040" if i % 5 == 0 else None)

# ---- episode 002: "Your WEAK dad trained you for 10 years"
for _c in [
    C("gary", 1.76, "#6FA8C9", kind="apron", apron="#FF78B0", hair="short", hair_color="#7A4A2A", glasses="#3A2A55", mustache="#7A4A2A", pants="#5A6B8C", shoe="#7A4A32", build=1.02),
    C("victor", 1.86, "#2A1F2E", kind="coat", hair="slick", hair_color="#C9CBD8", beard="#8D8A99", pants="#221C2A", build=1.14, legs=1.06, shoe="#141018"),
    C("brock", 1.76, "#C23B3B", kind="hoodie", hair="short", hair_color="#E2B04A", pants="#343A52", build=1.18, shoe="#F4F3FF"),
    C("leo", 1.68, "#F0A030", kind="sweater", hair="curly", hair_color="#3A2418", glasses="#2A2040", pants="#3B4A6B", build=.9, shoe="#E5484D"),
    C("ivy", 1.64, "#2FA89A", kind="sweater", hair="ponytail", hair_color="#241A33", pants="#3A3560", build=.9, shoe="#F4F3FF"),
    C("mom", 1.66, "#8C4BB5", kind="sweater", hair="long", hair_color="#5A2A1E", pants="#3A3560", build=.95, shoe="#5A2A40"),
    C("titan", 2.08, "#2E6B4F", kind="sweater", hair="flat", hair_color="#1C1A2A", beard="#1C1A2A", pants="#22252F", build=1.5, legs=1.08, shoe="#D9D9E4"),
    C("ref", 1.74, "#F1F1F8", kind="suit", tie="#15151F", hair="short", hair_color="#2A1E18", pants="#20222E"),
    C("lunch", 1.62, "#D97F8F", kind="apron", apron="#F4F3FF", hair="bun", hair_color="#8A5A3A", pants="#4D4570", build=1.15),
    C("grandma", 1.50, "#A33A55", kind="sweater", hair="bun", hair_color="#F1F1F6", glasses="#B98A2A", pants="#43304A", legs=.82),
]:
    CAST[_c["id"]] = _c
