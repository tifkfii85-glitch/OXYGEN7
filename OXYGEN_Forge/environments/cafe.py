"""Rain-soaked corner cafe, fully 3D (Blender). build() returns an update(t) callback for rain."""
import bpy, bmesh, math, random

def lin(c):
    return tuple(((v / 255) / 12.92 if v <= 10 else (((v / 255) + .055) / 1.055) ** 2.4) for v in c) + (1,)

_M = {}
def mat(c, rough=.6, emit=0.0):
    k = (c, rough, emit)
    if k not in _M:
        m = bpy.data.materials.new("m"); m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = lin(c); b.inputs["Roughness"].default_value = rough
        if emit:
            b.inputs["Emission Color"].default_value = lin(c); b.inputs["Emission Strength"].default_value = emit
        _M[k] = m
    return _M[k]

def _add(bm, m, loc, bevel=0.0):
    me = bpy.data.meshes.new("o"); bm.to_mesh(me); bm.free(); me.materials.append(m)
    o = bpy.data.objects.new("o", me); o.location = loc; bpy.context.scene.collection.objects.link(o)
    if bevel:
        md = o.modifiers.new("b", "BEVEL"); md.width = bevel; md.segments = 2
    return o

def box(loc, dim, m, bevel=.02):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=dim, verts=bm.verts)
    return _add(bm, m, loc, bevel)

def cyl(loc, r, h, m, r2=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=r, radius2=r if r2 is None else r2, depth=h)
    return _add(bm, m, loc)

def light(kind, loc, energy, color, size=1.0, rot=(0, 0, 0)):
    l = bpy.data.lights.new("l", kind); l.energy = energy; l.color = color
    if kind == "AREA": l.size = size
    o = bpy.data.objects.new("l", l); o.location = loc; o.rotation_euler = rot
    bpy.context.scene.collection.objects.link(o)

def build():
    _M.clear(); rnd = random.Random(7)
    wood, dwood, cream = mat((150, 98, 70)), mat((96, 62, 54)), mat((236, 214, 184), .8)
    box((0, 1, -.05), (10, 9, .1), mat((132, 96, 82), .35), 0)
    for x in range(-9, 10):
        box((x * .5, 1, .002), (.012, 9, .004), dwood, 0)
    # back wall with a big rainy window on the left
    box((2.1, 3.5, 1.7), (5.2, .2, 3.4), cream)
    box((-3.9, 3.5, 1.7), (1.4, .2, 3.4), cream)
    box((-1.85, 3.5, .35), (2.7, .2, .7), wood)
    box((-1.85, 3.5, 3.05), (2.7, .2, .7), cream)
    for x in (-3.2, -1.85, -.5):
        box((x, 3.42, 1.7), (.09, .08, 2.0), dwood)
    box((-1.85, 6, 1.7), (6, .1, 5), mat((66, 88, 132), 1, .55), 0)       # rainy sky
    for x, w, h in ((-3.3, 1.0, 2.2), (-2.1, .9, 1.7), (-.9, 1.1, 2.6), (.3, .8, 1.9)):
        box((x, 5.6, h / 2), (w, .2, h), mat((44, 50, 88)), .03)
        for i in range(8):
            box((x - w / 4 + (i % 2) * w / 2, 5.45, .5 + (i // 2) * .42), (.16, .05, .2), mat((255, 205, 120), .5, 2.0), 0)
    drops = [box((rnd.uniform(-3.2, -.5), rnd.uniform(3.8, 5.0), 0), (.007, .007, .2), mat((190, 215, 255), .2, .8), 0) for _ in range(130)]
    phase = [rnd.uniform(0, 3) for _ in drops]
    # counter, coffee machine, cups, card reader
    box((1.25, .62, .4), (2.3, .6, .8), wood, .04)
    box((1.25, .62, .83), (2.45, .72, .07), mat((226, 204, 176), .25))
    for i in range(9):
        box((.28 + i * .24, .31, .4), (.05, .03, .66), dwood)
    box((1.95, .75, 1.12), (.55, .4, .5), mat((190, 62, 66), .25), .08)
    box((1.95, .53, 1.16), (.36, .04, .18), mat((200, 205, 215), .2))
    for dx in (-.11, .11):
        cyl((1.95 + dx, .5, 1.01), .025, .1, mat((60, 60, 70), .2))
    for i, x in enumerate((1.5, 1.62, 1.74)):
        cyl((x, .55, .93), .045, .13, mat((250, 246, 238), .3), .058)
    box((.45, .4, .89), (.13, .18, .05), mat((40, 40, 56)))
    # shelves and menu board
    for z in (1.75, 2.25):
        box((1.9, 3.28, z), (2.2, .25, .05), dwood)
        for i in range(9):
            cyl((.95 + i * .24, 3.26, z + .13), .06, rnd.uniform(.14, .26), mat(rnd.choice([(214, 120, 90), (110, 160, 150), (235, 190, 110)])))
    box((.35, 3.36, 2.35), (.9, .05, .7), mat((44, 62, 60), .9))
    for i in range(5):
        box((.35 - rnd.uniform(0, .1), 3.32, 2.6 - i * .12), (rnd.uniform(.4, .68), .01, .025), cream, 0)
    # tables, chairs, pendant lamps, plant
    for x, y in ((-2.3, 1.9), (-3.0, .5)):
        cyl((x, y, .74), .42, .05, wood); cyl((x, y, .37), .045, .72, dwood); cyl((x, y, .02), .22, .04, dwood)
        cyl((x + .12, y, .83), .045, .11, mat((250, 246, 238)), .055)
        box((x - .6, y, .46), (.42, .42, .07), dwood); box((x - .79, y, .76), (.06, .42, .6), dwood)
    for x in (-.9, .55, 1.9):
        cyl((x, 1.1, 2.95), .008, .9, dwood); cyl((x, 1.1, 2.45), .2, .17, mat((52, 108, 104), .4), .06)
        cyl((x, 1.1, 2.355), .11, .03, mat((255, 214, 150), .5, 6))
        light("POINT", (x, 1.0, 2.25), 28, (1, .72, .45))
    cyl((2.75, 2.4, .25), .2, .5, mat((180, 100, 76)), .26)
    for i in range(14):
        cyl((2.75 + rnd.uniform(-.22, .22), 2.4 + rnd.uniform(-.2, .2), rnd.uniform(.6, 1.15)), .11, .24, mat((78, 140, 96)), .01)
    wd = bpy.data.worlds.new("w"); bpy.context.scene.world = wd; wd.use_nodes = True
    bg = wd.node_tree.nodes["Background"]; bg.inputs["Color"].default_value = lin((110, 128, 176)); bg.inputs["Strength"].default_value = .55
    light("AREA", (-1.5, -2.5, 3.0), 90, (1, .9, .82), 2.5, (math.radians(55), 0, math.radians(-25)))
    light("AREA", (-1.8, 3.0, 2.2), 55, (.55, .7, 1), 2.0, (math.radians(-90), 0, 0))

    def update(t):
        for d, p in zip(drops, phase):
            d.location.z = 3.0 - ((t * 3.2 + p) % 3.0)
    return update
