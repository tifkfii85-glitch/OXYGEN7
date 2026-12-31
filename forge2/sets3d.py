"""Forge 2 environments: real 3D sets modelled in Blender and path traced with Cycles.
World: x right, y away from the camera, z up, metres. Characters stand on z=0."""
import math, random
import bpy
from mathutils import Vector

_mats = {}
def rgb(h):
    return tuple((int(h[i:i + 2], 16) / 255) ** 2.2 for i in (1, 3, 5)) + (1,)

def mat(color, rough=.6, emit=0.0, noise=0.0, scale=6.0, bump=0.0, metal=0.0):
    key = (color, rough, emit, noise, scale, bump, metal)
    if key in _mats: return _mats[key]
    m = bpy.data.materials.new(color); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = rgb(color); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = rgb(color); b.inputs["Emission Strength"].default_value = emit
    if noise or bump:
        tc = nt.nodes.new("ShaderNodeNewGeometry"); n = nt.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = scale; n.inputs["Detail"].default_value = 6
        nt.links.new(tc.outputs["Position"], n.inputs["Vector"])
        if noise:
            ramp = nt.nodes.new("ShaderNodeValToRGB")
            ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = .35, .65
            c = rgb(color)
            ramp.color_ramp.elements[0].color = tuple(v * (1 - noise) for v in c[:3]) + (1,)
            ramp.color_ramp.elements[1].color = tuple(min(1, v * (1 + noise)) for v in c[:3]) + (1,)
            nt.links.new(n.outputs["Fac"], ramp.inputs["Fac"]); nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
        if bump:
            bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump
            nt.links.new(n.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    _mats[key] = m; return m

def _link(name, mesh, m, bevel=0.0):
    o = bpy.data.objects.new(name, mesh); bpy.context.scene.collection.objects.link(o)
    mesh.materials.append(m)
    if bevel:
        md = o.modifiers.new("b", "BEVEL"); md.width = bevel; md.segments = 3
        for p in mesh.polygons: p.use_smooth = True
    return o

def box(x, y, z, sx, sy, sz, m, bevel=.015, rz=0.0):
    """Centre (x,y), bottom z, sizes."""
    me = bpy.data.meshes.new("box")
    hx, hy = sx / 2, sy / 2
    v = [(-hx, -hy, 0), (hx, -hy, 0), (hx, hy, 0), (-hx, hy, 0), (-hx, -hy, sz), (hx, -hy, sz), (hx, hy, sz), (-hx, hy, sz)]
    me.from_pydata(v, [], [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    o = _link("box", me, m, min(bevel, min(sx, sy, sz) * .4)); o.location = (x, y, z); o.rotation_euler.z = rz
    return o

_prim = {}
def _template(kind):
    import bmesh
    me = bpy.data.meshes.new(kind); bm = bmesh.new()
    if kind == "cyl": bmesh.ops.create_cone(bm, cap_ends=True, segments=32, radius1=1, radius2=1, depth=1)
    elif kind == "cone": bmesh.ops.create_cone(bm, cap_ends=True, segments=32, radius1=1, radius2=.72, depth=1)
    else: bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1)
    bm.to_mesh(me); bm.free(); return me

def prim(kind, x, y, z, sx, sy, sz, m, smooth=True, rx=0.0, ry=0.0, rz=0.0):
    me = _template(kind)
    o = _link(kind, me, m)
    if smooth:
        for p in me.polygons: p.use_smooth = len(p.vertices) < 5
    o.location = (x, y, z); o.scale = (sx, sy, sz); o.rotation_euler = (rx, ry, rz)
    return o

def cyl(x, y, z, r, h, m, **kw): return prim("cyl", x, y, z + h / 2, r, r, h, m, **kw)
def ball(x, y, z, r, m, sz=None): return prim("ico", x, y, z, r, r, sz or r, m)

def plant(x, y, s=1.0, pot="#C8603C"):
    rnd = random.Random(int(x * 97 + y * 31))
    prim("cone", x, y, .17 * s, .2 * s, .2 * s, .34 * s, mat(pot, .7), rx=math.pi)
    for i in range(46):
        a, rr = rnd.uniform(0, 6.28), rnd.uniform(0, .24) * s
        prim("ico", x + math.cos(a) * rr, y + math.sin(a) * rr, (.42 + rnd.uniform(0, .55)) * s, .11 * s, .11 * s, .03 * s,
             mat(rnd.choice(["#2F7A45", "#3C9155", "#25663B"]), .55), rx=rnd.uniform(-.8, .8), ry=rnd.uniform(-.8, .8))

def books(x, y, z, width, depth=.2, seed=1):
    rnd = random.Random(seed); p = x - width / 2
    while p < x + width / 2 - .05:
        w, h = rnd.uniform(.035, .075), rnd.uniform(.24, .33)
        box(p + w / 2, y, z, w * .94, depth, h, mat(rnd.choice(["#7B4BA8", "#C8432F", "#E0A72E", "#2F6FB5", "#EDE5D3", "#1F7A68"]), .5), .006)
        p += w

def window(x, y, z, w, h, sky="#BFE6FF", strength=2.2, frame="#EADBC0"):
    box(x, y - .02, z, w, .02, h, mat(sky, 1, emit=strength), 0)
    if strength > 1:
        for dx, r in ((-.32, .26), (-.06, .2), (.3, .34)):
            ball(x + dx * w, y - .05, z + .06, r * w * .5, mat("#3F8A4A", .9, emit=.25), r * w * .55)
    fm = mat(frame, .5)
    for dx in (-w / 2, 0, w / 2): box(x + dx, y - .12, z, .06 if dx else .045, .08, h, fm)
    for dz in (0, h * .55, h): box(x, y - .12, z + dz - .03, w + .12, .08, .06, fm)

def frame_pic(x, y, z, w, h, inner):
    box(x, y, z, w, .04, h, mat("#4A2A1C", .5)); box(x, y - .025, z + .05, w - .1, .012, h - .1, mat(inner, .8), 0)

def chair(x, y, color="#A8622F", rz=0.0):
    m = mat(color, .5, noise=.15, scale=14)
    box(x, y, .46, .44, .42, .06, m, rz=rz)
    for dx in (-.18, .18):
        for dy in (-.17, .17): box(x + dx, y + dy, 0, .045, .045, .46, m)
    box(x, y + .19, .5, .44, .045, .5, m)

def table(x, y, w, d, h=.76, color="#8C4F2A"):
    m = mat(color, .42, noise=.2, scale=9)
    box(x, y, h - .06, w, d, .06, m)
    for dx in (-w / 2 + .08, w / 2 - .08):
        for dy in (-d / 2 + .08, d / 2 - .08): box(x + dx, y + dy, 0, .07, .07, h - .06, m)

def plank_floor(color, x0=-6, x1=6, y0=-4, y1=3.2):
    rnd = random.Random(7); base = rgb(color)
    y = y0
    while y < y1:
        x = x0 - rnd.uniform(0, 1.2)
        while x < x1:
            w = rnd.uniform(1.1, 1.9); f = rnd.choice([.82, .92, 1.0, 1.1])
            c = "#%02x%02x%02x" % tuple(min(255, int(int(color[i:i + 2], 16) * f)) for i in (1, 3, 5))
            box(x + w / 2, y + .11, -.04, w - .012, .208, .04, mat(c, .38, noise=.16, scale=11, bump=.04), .004)
            x += w
        y += .22
    box(0, 0, -.1, 14, 10, .05, mat("#3A2012", .9), 0)

def shell(wall, floor_top=3.0, depth=3.0, trim="#F1E6D0"):
    box(0, depth + .1, 0, 12, .2, 3.6, mat(wall, .85, noise=.04, scale=30, bump=.06), 0)
    box(0, depth - .02, 0, 12, .05, .14, mat(trim, .5))

def curtain(x, y, z, h, color="#D9662C"):
    for i in range(6):
        prim("cyl", x + (i - 2.5) * .095, y - (i % 2) * .045, z + h / 2, .062, .062, h, mat(color, .9, noise=.08, scale=40))

def lamp(x, y, z):
    cyl(x, y, z, .11, .03, mat("#22223A", .3)); cyl(x, y, z, .018, .42, mat("#22223A", .3))
    prim("cone", x, y, z + .5, .19, .19, .24, mat("#FFD873", .8, emit=3.2))

def living(night=False):
    shell("#8DAF8A"); plank_floor("#A65F31")
    for r, c, z in ((1.55, "#E9D3A6", .004), (1.3, "#8E2F45", .007), (1.12, "#E9D3A6", .010)):
        prim("cyl", 0, .1, z, r, r * .72, .008, mat(c, .95, noise=.1, scale=45, bump=.1))
    window(-.05, 3.0, .95, 1.9, 1.75, "#24305E" if night else "#A9D6F5", .5 if night else 1.25)
    curtain(-1.33, 2.86, .55, 2.5); curtain(1.23, 2.86, .55, 2.5)
    table(-2.25, 2.35, 1.35, .6, .72); lamp(-2.55, 2.4, .72)
    cyl(-1.82, 2.3, .72, .075, .13, mat("#1E9DA8", .25)); box(-2.15, 2.28, .72, .34, .24, .045, mat("#B73B2E", .5))
    frame_pic(-2.25, 2.96, 1.6, .55, .75, "#D98C5F"); frame_pic(-1.62, 2.96, 2.0, .35, .42, "#5F7FA8"); frame_pic(1.9, 2.96, 2.25, .45, .35, "#C9A23C")
    wood = mat("#5B2E18", .45, noise=.2, scale=8)
    box(2.45, 2.78, 0, 1.25, .34, 2.0, wood); 
    for i, z in enumerate((.2, .72, 1.24)):
        box(2.45, 2.58, z, 1.13, .1, .04, wood); books(2.45, 2.56, z + .04, 1.06, seed=3 + i)
    plant(1.55, 2.35, 1.15)
    for x, y, z, c in ((1.98, .35, 0, "#2A63C4"), (2.24, .52, 0, "#E3A81F"), (2.08, .42, .24, "#CF3B2B")):
        box(x, y, z, .24, .24, .24, mat(c, .45), .035, rz=.3 + x)
    # sofa edge, out of the action
    sofa = mat("#2F6F8F", .9, noise=.08, scale=50, bump=.1)
    box(-3.1, 1.2, 0, .9, 1.9, .42, sofa, .12); box(-3.45, 1.2, .4, .3, 1.9, .55, sofa, .12)

def kitchen(night=False):
    shell("#E7B765"); 
    for i in range(-9, 10):
        for j in range(-8, 7):
            box(i * .5, j * .5, -.04, .49, .49, .04, mat("#F0E6CF" if (i + j) % 2 else "#3E8E77", .28, noise=.06, scale=15), .006)
    box(0, 0, -.1, 14, 10, .05, mat("#554433", .9), 0)
    cab, top = mat("#22705C", .42), mat("#E9DDC4", .22, noise=.12, scale=30)
    for x in (-2.35, -1.6, -.85, -.1, .65):
        box(x, 2.68, 0, .73, .62, .86, cab, .025); box(x, 2.355, .66, .26, .025, .035, mat("#D8B25A", .25, metal=1))
    box(-.85, 2.64, .86, 3.85, .72, .06, top)
    for x in (-2.5, -1.75, 1.0 - 1.0): box(x, 2.82, 1.72, .72, .34, .7, cab, .025)
    window(1.0, 3.0, 1.15, 1.1, 1.15, "#22305C" if night else "#A9D6F5", .5 if night else 1.3)
    for i in range(12):
        for j in range(3):
            box(-3.0 + i * .26, 2.985, .93 + j * .19, .25, .012, .18, mat("#F4EBD8", .2), .004)
    # stove pot, jars, hanging pans
    box(-1.6, 2.62, .92, .5, .5, .03, mat("#1B1B22", .3)); cyl(-1.6, 2.62, .95, .17, .2, mat("#B9C0CC", .22, metal=1))
    for i, c in enumerate(("#C8432F", "#E0A72E", "#7B4BA8")):
        cyl(-.55 + i * .2, 2.72, .92, .07, .2 + .04 * i, mat(c, .2)); cyl(-.55 + i * .2, 2.72, 1.12 + .04 * i, .074, .035, mat("#6B4022", .5))
    box(2.55, 2.55, 0, .85, .72, 1.95, mat("#E8EEF2", .2), .09); box(2.2, 2.17, .9, .05, .05, .65, mat("#9AA3B5", .25, metal=1))
    table(2.25, .9, .9, .8); chair(2.1, .15, rz=.15); 
    cyl(2.1, .85, .76, .13, .03, mat("#F6F3EC", .2)); ball(2.45, 1.05, .84, .085, mat("#D63A2F", .3)); ball(2.3, 1.12, .83, .075, mat("#E9A328", .35))
    plant(-2.85, 1.9, .9, "#E9DDC4")

def arena(night=False):
    plank_floor("#B97A41", -8, 8, -4, 6)
    box(0, .5, .002, 4.6, 3.0, .012, mat("#1E55B8", .75, noise=.08, scale=30, bump=.08), .004)
    for x, y, sx, sy in ((0, -.95, 4.6, .09), (0, 1.95, 4.6, .09), (-2.26, .5, .09, 3.0), (2.26, .5, .09, 3.0)):
        box(x, y, .012, sx, sy, .006, mat("#F3C33B", .6), 0)
    box(0, 5.9, 0, 16, .2, 5, mat("#241A45", .9), 0)
    rnd = random.Random(5)
    shirts = ["#C8432F", "#E0A72E", "#2F6FB5", "#7B4BA8", "#1F9A78", "#EDE5D3", "#D65A94"]
    for row in range(4):
        y, z = 2.9 + row * .6, .25 + row * .36
        box(0, y + .15, 0, 12, .6, z, mat("#3B2D66", .7))
        for i in range(-13, 14):
            x = i * .43 + rnd.uniform(-.09, .09) + (row % 2) * .2
            m = mat(rnd.choice(shirts), .7)
            prim("cone", x, y, z + .2, .14, .12, .4, m); ball(x, y, z + .53, .135, mat("#E7E6F6", .6))
    box(0, 5.75, 2.55, 3.6, .08, .6, mat("#8E1730", .5))
    t = bpy.data.curves.new("t", "FONT"); t.body = "SATURDAY SHOWDOWN"; t.align_x = "CENTER"; t.align_y = "CENTER"; t.size = .31; t.extrude = .01
    o = bpy.data.objects.new("t", t); bpy.context.scene.collection.objects.link(o); o.location = (0, 5.69, 2.85); o.rotation_euler = (math.pi / 2, 0, 0)
    t.materials.append(mat("#FFD861", .5, emit=2.0))
    for x in (-3.3, 3.3):
        cyl(x, 2.5, 0, .05, 3.0, mat("#22223A", .3, metal=1)); box(x, 2.45, 2.95, .55, .25, .3, mat("#FFF3D0", .5, emit=8))

SETS = {"living": (living, {}), "living_night": (living, {"night": True}), "kitchen": (kitchen, {}), "kitchen_night": (kitchen, {"night": True}), "arena": (arena, {})}

def area(name, loc, target, energy, color, size):
    l = bpy.data.lights.new(name, "AREA"); l.energy = energy; l.color = rgb(color)[:3]; l.size = size
    o = bpy.data.objects.new(name, l); bpy.context.scene.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

def build(name):
    bpy.ops.wm.read_factory_settings(use_empty=True); _mats.clear()
    fn, kw = SETS[name]; fn(**kw)
    sc = bpy.context.scene
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    night = name.endswith("night") or name == "arena"
    bg.inputs["Color"].default_value = rgb("#27305E" if night else "#FFF1DC"); bg.inputs["Strength"].default_value = .5 if night else .55
    if name == "arena":
        area("key", (-2.5, -2.5, 4.2), (0, .8, 0), 190, "#FFE8C4", 2.0)
        area("fill", (3, -1.5, 2.5), (0, .5, .5), 60, "#8FA8FF", 2.5)
        area("crowd", (0, 1.5, 4.0), (0, 4, .5), 90, "#C79BFF", 4.0)
    elif night:
        area("moon", (.2, 2.2, 2.6), (-.6, 0, 0), 45, "#8FA8FF", 1.2)
        area("warm", (-2.6, -1.2, 2.4), (0, .5, .5), 55, "#FFC27A", 1.5)
    else:
        area("sun", (-3.4, -1.4, 3.1), (.2, .8, 0), 170, "#FFD6A0", .7)
        area("win", (0, 2.6, 2.3), (0, 0, .4), 55, "#DCEBFF", 1.6)
        area("fill", (3.0, -3.0, 2.0), (0, 1, .8), 35, "#FFF4E8", 3.0)

def render(cam, path, samples, size):
    """cam = dict(eye, target, lens, focus). Writes a PNG plate."""
    sc = bpy.context.scene
    c = bpy.data.cameras.new("c"); c.lens = cam["lens"]; c.sensor_width = 36
    c.dof.use_dof = True; c.dof.focus_distance = cam["focus"]; c.dof.aperture_fstop = cam.get("fstop", 1.4)
    o = bpy.data.objects.new("cam", c); sc.collection.objects.link(o); o.location = cam["eye"]
    o.rotation_euler = (Vector(cam["target"]) - Vector(cam["eye"])).to_track_quat("-Z", "Y").to_euler()
    sc.camera = o
    sc.render.engine = "CYCLES"; sc.cycles.samples = samples; sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4; sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = .03
    sc.render.use_persistent_data = True
    sc.render.resolution_x, sc.render.resolution_y = size
    sc.view_settings.view_transform = "Standard"; sc.view_settings.exposure = -.1
    sc.render.filepath = str(path); bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(o)
