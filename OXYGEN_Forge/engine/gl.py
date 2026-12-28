"""Headless OpenGL (EGL; llvmpipe works): lit 3D sets with a sun shadow map, plus 2.5D character billboards."""
import math
import moderngl
import numpy as np

W, H = 1280, 720

VS = """#version 330
uniform mat4 vp; uniform mat4 lightvp; uniform mat4 model;
in vec3 p; in vec3 n; in vec3 c; in vec2 uv; in float e;
out vec3 vn; out vec3 vc; out vec2 vuv; out float ve; out vec4 ls; out vec3 wp;
void main(){ vec4 w = model*vec4(p,1); wp=w.xyz; gl_Position = vp*w; vn=mat3(model)*n; vc=c; vuv=uv; ve=e; ls=lightvp*w; }"""
FS = """#version 330
uniform vec3 sundir, suncol, ambsky, ambgnd, fogcol, eye; uniform float fogd; uniform int textured;
uniform sampler2D tex; uniform sampler2DShadow shadow;
uniform vec3 lpos[4]; uniform vec3 lcol[4];
in vec3 vn; in vec3 vc; in vec2 vuv; in float ve; in vec4 ls; in vec3 wp; out vec4 o;
void main(){
  vec3 base = vc; if(textured==1) base = texture(tex,vuv).rgb;
  vec3 N = normalize(vn);
  vec3 s = ls.xyz/ls.w*0.5+0.5; float sh = 1.0;
  if(s.x>0.&&s.x<1.&&s.y>0.&&s.y<1.&&s.z<1.){ sh=0.; vec2 px=1.0/vec2(textureSize(shadow,0));
    for(int i=-1;i<=1;i++) for(int j=-1;j<=1;j++) sh+=texture(shadow, vec3(s.xy+vec2(i,j)*px*1.3, s.z-0.0025)); sh/=9.; }
  vec3 light = mix(ambgnd, ambsky, N.y*0.5+0.5) + suncol*max(dot(N,sundir),0.)*sh;
  for(int i=0;i<4;i++){ vec3 d=lpos[i]-wp; float r=length(d); light += lcol[i]*max(dot(N,d/r),0.15)/(1.0+r*r*0.35); }
  vec3 col = mix(base*light, base, clamp(ve,0.,1.));
  float lum = dot(col, vec3(0.299,0.587,0.114));       // livelier, sunnier set colours (characters are not graded)
  col = clamp(mix(vec3(lum), col, 1.17) * vec3(1.05,1.015,0.97), 0.0, 1.0);
  float f = 1.0-exp(-fogd*max(0.,length(wp-eye)-6.0));
  o = vec4(mix(col,fogcol,f), 1);
}"""
DVS = """#version 330
uniform mat4 lightvp; uniform mat4 model; in vec3 p; void main(){ gl_Position = lightvp*model*vec4(p,1); }"""
DFS = "#version 330\nvoid main(){}"
BVS = """#version 330
uniform mat4 vp; in vec3 p; in vec2 uv; out vec2 v; void main(){ gl_Position=vp*vec4(p,1); v=uv; }"""
BFS = """#version 330
uniform sampler2D tex; uniform vec3 tint; uniform float alpha; in vec2 v; out vec4 o;
void main(){ vec4 t=texture(tex,v); if(t.a<0.02) discard; o=vec4(t.rgb*tint,t.a)*alpha; }"""
SKV = "#version 330\nin vec2 p; out float y; void main(){ gl_Position=vec4(p,0.9999,1); y=p.y; }"
SKF = "#version 330\nuniform vec3 top,bot; uniform float horizon; in float y; out vec4 o; void main(){ o=vec4(mix(bot,top,smoothstep(horizon,horizon+1.1,y)),1); }"

def perspective(fovy, aspect, near=.08, far=300):
    f = 1 / math.tan(math.radians(fovy) / 2)
    return np.array([[f / aspect, 0, 0, 0], [0, f, 0, 0], [0, 0, (far + near) / (near - far), 2 * far * near / (near - far)], [0, 0, -1, 0]], "f4")

def look_at(eye, target, roll=0.0):
    eye, target = np.array(eye, "f4"), np.array(target, "f4")
    fw = target - eye; fw /= np.linalg.norm(fw)
    up = np.array([math.sin(roll), math.cos(roll), 0], "f4")
    s = np.cross(fw, up); s /= np.linalg.norm(s); u = np.cross(s, fw)
    m = np.eye(4, dtype="f4"); m[0, :3], m[1, :3], m[2, :3] = s, u, -fw
    m[:3, 3] = -m[:3, :3] @ eye
    return m

def ortho(r, near, far):
    return np.array([[1 / r, 0, 0, 0], [0, 1 / r, 0, 0], [0, 0, -2 / (far - near), -(far + near) / (far - near)], [0, 0, 0, 1]], "f4")

def tb(m):
    return m.T.astype("f4").tobytes()

class Renderer:
    def __init__(s):
        s.ctx = ctx = moderngl.create_context(standalone=True, backend="egl")
        s.prog = ctx.program(vertex_shader=VS, fragment_shader=FS)
        s.dprog = ctx.program(vertex_shader=DVS, fragment_shader=DFS)
        s.bprog = ctx.program(vertex_shader=BVS, fragment_shader=BFS)
        s.sprog = ctx.program(vertex_shader=SKV, fragment_shader=SKF)
        s.msaa = ctx.framebuffer([ctx.renderbuffer((W, H), 4, samples=4)], ctx.depth_renderbuffer((W, H), samples=4))
        s.out = ctx.framebuffer([ctx.renderbuffer((W, H), 4)])
        s.sdepth = ctx.depth_texture((2048, 2048)); s.sdepth.compare_func = "<="
        s.sfbo = ctx.framebuffer(depth_attachment=s.sdepth)
        s.sky = ctx.vertex_array(s.sprog, ctx.buffer(np.array([-1, -1, 1, -1, -1, 1, 1, 1], "f4").tobytes()), "p")
        s.quad = ctx.buffer(reserve=4 * 5 * 4, dynamic=True)
        s.qvao = ctx.vertex_array(s.bprog, [(s.quad, "3f 2f", "p", "uv")])
        s.textures, s.scenes = {}, {}

    def upload(s, scene):
        """scene.meshes() -> list of (vertex array N x 12, texture RGBA or None, mover or None)."""
        items = []
        for verts, tex, mover in scene.meshes():
            vbo = s.ctx.buffer(verts.astype("f4").tobytes())
            vao = s.ctx.vertex_array(s.prog, [(vbo, "3f 3f 3f 2f 1f", "p", "n", "c", "uv", "e")])
            dvao = s.ctx.vertex_array(s.dprog, [(vbo, "3f 36x", "p")])
            t = None
            if tex is not None:
                t = s.ctx.texture((tex.shape[1], tex.shape[0]), 4, tex.tobytes()); t.build_mipmaps()
            items.append((vao, dvao, t, mover))
        return items

    def render(s, key, scene, cam, t, sprites, extra=()):
        """cam=(eye,target,fov,roll). sprites: list of (rgba, corners[4], tint, alpha, key)."""
        if key not in s.scenes:
            s.scenes[key] = s.upload(scene)
        items, env, ctx = s.scenes[key], scene.env, s.ctx
        eye, target, fov, roll = cam
        vp = perspective(fov, W / H) @ look_at(eye, target, roll)
        sun = np.array(env["sundir"], "f4"); sun /= np.linalg.norm(sun)
        focus = np.array([target[0], 0, target[2]], "f4")
        lvp = ortho(14, 1, 90) @ look_at(focus + sun * 40, focus + np.array([0, 0, 1e-3], "f4"))
        models = [np.eye(4, dtype="f4") if m is None else m(t) for *_, m in items]
        for ekey, escene, at in extra:            # per-shot furniture
            if ekey not in s.scenes:
                s.scenes[ekey] = s.upload(escene)
            move = np.eye(4, dtype="f4"); move[:3, 3] = at
            items = items + s.scenes[ekey]
            models += [move] * len(s.scenes[ekey])
        ctx.enable_only(moderngl.DEPTH_TEST)
        s.sfbo.use(); ctx.clear(); s.dprog["lightvp"].write(tb(lvp))
        for (vao, dvao, tex, mover), m in zip(items, models):
            s.dprog["model"].write(tb(m)); dvao.render()
        s.msaa.use(); ctx.clear()
        ctx.disable(moderngl.DEPTH_TEST)
        fwd = np.array(target, "f4") - np.array(eye, "f4")
        pitch = math.atan2(fwd[1], math.hypot(fwd[0], fwd[2]))
        s.sprog["top"].value, s.sprog["bot"].value = env["sky_top"], env["sky_bot"]
        s.sprog["horizon"].value = -math.tan(pitch) / math.tan(math.radians(fov) / 2)
        s.sky.render(moderngl.TRIANGLE_STRIP)
        ctx.enable(moderngl.DEPTH_TEST)
        p = s.prog
        p["vp"].write(tb(vp)); p["lightvp"].write(tb(lvp)); p["eye"].value = tuple(map(float, eye))
        p["sundir"].value = tuple(map(float, sun))
        for k in ("suncol", "ambsky", "ambgnd", "fogcol"):
            p[k].value = env[k]
        p["fogd"].value = env.get("fog", 0.0)
        lights = (env.get("lights", []) + [((0, -99, 0), (0, 0, 0))] * 4)[:4]
        p["lpos"].value = [tuple(map(float, a)) for a, _ in lights]
        p["lcol"].value = [tuple(map(float, b)) for _, b in lights]
        s.sdepth.use(1); p["shadow"].value = 1; p["tex"].value = 0
        for (vao, dvao, tex, mover), m in zip(items, models):
            p["model"].write(tb(m)); p["textured"].value = 1 if tex else 0
            if tex:
                tex.use(0)
            vao.render()
        ctx.enable(moderngl.BLEND); ctx.blend_func = moderngl.ONE, moderngl.ONE_MINUS_SRC_ALPHA
        s.bprog["vp"].write(tb(vp))
        view = fwd / np.linalg.norm(fwd)          # far to near along the view axis
        order = sorted(sprites, key=lambda q: -float(np.dot(np.mean(q[1], axis=0) - np.array(eye), view)))
        for rgba, corners, tint, alpha, tkey in order:
            size = (rgba.shape[1], rgba.shape[0])
            tex = s.textures.get(tkey)
            if tex is None or tex.size != size:
                if tex is not None:
                    tex.release()
                tex = s.textures[tkey] = ctx.texture(size, 4)
                tex.repeat_x = tex.repeat_y = False
            tex.write(rgba.tobytes()); tex.use(0)
            bl, br, tl, tr = corners
            data = [(*bl, 0, 1), (*br, 1, 1), (*tl, 0, 0), (*tr, 1, 0)]
            s.quad.write(np.array(data, "f4").tobytes())
            s.bprog["tint"].value, s.bprog["alpha"].value = tint, alpha
            s.qvao.render(moderngl.TRIANGLE_STRIP)
        ctx.copy_framebuffer(s.out, s.msaa)
        buf = s.out.read(components=4)
        img = np.frombuffer(buf, np.uint8).reshape(H, W, 4)[::-1].copy()
        img[..., 3] = 255
        return img, vp
