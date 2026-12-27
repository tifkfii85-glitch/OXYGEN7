"""Stage 07: render a frame range in Blender. 2.5D sprites on billboards inside the 3D set.
Resumable: valid PNGs are kept; each frame is written to a temp name then renamed."""
import hashlib, importlib, json, math, os, shutil, tempfile
from PIL import Image
from characters.generator import draw_character, AGES, age_group, W, H, FOOT

QUALITY = {"preview": (480, 270, 6), "draft": (960, 540, 16), "high": (1920, 1080, 40)}

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def valid_png(p):
    try:
        with Image.open(p) as im:
            im.load()
        return True
    except Exception:
        return False

def frame_keys(frames, cast, environment, quality):
    """One key per frame. Only render inputs count, so editing validation, handoff or docs never invalidates frames."""
    code = hashlib.sha256()
    files = [f"characters/{d}{n}" for d in ("", "base_character/") for n in sorted(os.listdir(f"{ROOT}/characters/{d}")) if n.endswith(".py")]
    for rel in files + ["props/held.py", f"environments/{environment}.py", "render/render3d.py"]:
        with open(f"{ROOT}/{rel}", "rb") as f:
            code.update(f.read())
    base = [code.hexdigest(), cast, environment, quality]
    return {f["i"]: hashlib.sha256(json.dumps(base + [round(f["t"], 4), f["cam"], f["actors"]], sort_keys=True).encode()).hexdigest()[:16]
            for f in frames}

def frame_ok(outdir, i, key):
    try:
        with open(f"{outdir}/{i:05d}.json") as j:
            return json.load(j)["key"] == key and valid_png(f"{outdir}/{i:05d}.png")
    except (OSError, ValueError, KeyError):
        return False

def head_units(spec):
    ry, leg, torso, *_ = AGES[age_group(spec["age"])]
    return leg + 18 + torso + ry * 1.93

def _billboard(bpy, name):
    me = bpy.data.meshes.new(name)
    me.from_pydata([(0, 0, 0)] * 4, [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new()
    for k, c in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]):
        uv.data[k].uv = c
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    tx = nt.nodes.new("ShaderNodeTexImage"); tx.extension = "CLIP"
    dim = nt.nodes.new("ShaderNodeVectorMath"); dim.operation = "SCALE"; dim.inputs[3].default_value = .4
    nt.links.new(tx.outputs["Color"], dim.inputs[0])
    nt.links.new(dim.outputs[0], b.inputs["Base Color"])           # reacts to scene light
    nt.links.new(tx.outputs["Color"], b.inputs["Emission Color"])  # keeps drawn colour
    b.inputs["Emission Strength"].default_value = .62
    b.inputs["Specular IOR Level"].default_value = 0; b.inputs["Roughness"].default_value = 1
    nt.links.new(tx.outputs["Alpha"], b.inputs["Alpha"])
    me.materials.append(m)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    return o, tx

def render(frames, cast, environment, outdir, quality="draft", start=0, end=None, log=print):
    import bpy
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector
    os.makedirs(outdir, exist_ok=True)
    end = len(frames) if end is None else end
    keys = frame_keys(frames, cast, environment, quality)
    todo = [f for f in frames[start:end] if f["src"] == f["i"] and not frame_ok(outdir, f["i"], keys[f["i"]])]
    log(f"render: {len(todo)} frames to do in [{start},{end})")
    if not todo:
        return
    bpy.ops.wm.read_factory_settings(use_empty=True)
    update = importlib.import_module(f"environments.{environment}").build()
    sc = bpy.context.scene
    cam = bpy.data.cameras.new("cam"); co = bpy.data.objects.new("cam", cam); sc.collection.objects.link(co); sc.camera = co
    w, h, samples = QUALITY[quality]
    sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = samples; sc.cycles.use_denoising = True
    sc.cycles.transparent_max_bounces = 32; sc.render.use_persistent_data = True
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, 100
    sc.view_settings.view_transform = "Standard"
    boards = {cid: _billboard(bpy, cid) for cid in frames[0]["actors"]}
    with tempfile.TemporaryDirectory() as tmp:
        for f in todo:
            pos, target, lens = f["cam"]
            co.location = pos; co.rotation_euler = (Vector(target) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
            cam.lens = lens
            update(f["t"])
            anchors, quads = {}, {}
            for cid, a in f["actors"].items():
                spec = cast[cid]; o, tx = boards[cid]
                sprite = draw_character(spec, a["pose"], a["expression"], a["viseme"], a["blink"], a["turn"],
                                        ss=1 if quality == "preview" else 2)
                path = f"{tmp}/{cid}_{f['i']:05d}.png"  # unique name: Cycles caches textures by path
                sprite.save(path, compress_level=1)
                old = tx.image
                tx.image = bpy.data.images.load(path)
                if old:
                    bpy.data.images.remove(old)
                k = spec["height_m"] / head_units(spec)
                x0, x1, z0, z1 = -W / 2 * k, W / 2 * k, -(H - FOOT) * k, FOOT * k
                for v, co_ in zip(o.data.vertices, [(x0, 0, z0), (x1, 0, z0), (x1, 0, z1), (x0, 0, z1)]):
                    v.co = co_
                o.data.update()
                o.location = a["pos"]
                o.rotation_euler = (0, 0, math.atan2(pos[0] - a["pos"][0], a["pos"][1] - pos[1]))
                bpy.context.view_layer.update()
                p = world_to_camera_view(sc, co, Vector(a["pos"]) + Vector((0, 0, spec["height_m"])))
                anchors[cid] = [p.x, 1 - p.y]
                corners = [world_to_camera_view(sc, co, o.matrix_world @ o.data.vertices[n].co) for n in (3, 0, 1, 2)]
                quads[cid] = [[c.x, 1 - c.y] for c in corners]
            final = f"{outdir}/{f['i']:05d}.png"
            sc.render.filepath = f"{tmp}/frame.png"
            bpy.ops.render.render(write_still=True)
            shutil.move(f"{tmp}/frame.png", final + ".part")
            os.replace(final + ".part", final)
            with open(f"{outdir}/{f['i']:05d}.json", "w") as j:   # written last: marks the frame complete
                json.dump({"key": keys[f["i"]], "anchors": anchors, "quads": quads}, j)
            log(f"frame {f['i']} done")
