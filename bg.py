import bpy,math,random,sys,bmesh
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene; random.seed(3)
def lin(c): return tuple(((v/255)/12.92 if v/255<=.04045 else (((v/255)+.055)/1.055)**2.4) for v in c)+(1,)
M={}
def mat(c,rough=.6,emit=0):
    k=(c,rough,emit)
    if k not in M:
        m=bpy.data.materials.new('m'); m.use_nodes=True
        b=m.node_tree.nodes['Principled BSDF']
        b.inputs['Base Color'].default_value=lin(c); b.inputs['Roughness'].default_value=rough
        b.inputs['Specular IOR Level'].default_value=.25
        if emit: b.inputs['Emission Color'].default_value=lin(c); b.inputs['Emission Strength'].default_value=emit
        M[k]=m
    return M[k]
def outline_mat():
    m=bpy.data.materials.new('ink'); m.use_nodes=True; n=m.node_tree.nodes; n.clear(); L=m.node_tree.links
    o=n.new('ShaderNodeOutputMaterial'); mx=n.new('ShaderNodeMixShader'); g=n.new('ShaderNodeNewGeometry')
    lp=n.new('ShaderNodeLightPath'); mu=n.new('ShaderNodeMath'); mu.operation='MULTIPLY'
    inv=n.new('ShaderNodeMath'); inv.operation='SUBTRACT'; inv.inputs[0].default_value=1
    t=n.new('ShaderNodeBsdfTransparent'); e=n.new('ShaderNodeEmission'); e.inputs['Color'].default_value=lin((34,18,76))
    L.new(g.outputs['Backfacing'],inv.inputs[1])
    L.new(inv.outputs[0],mu.inputs[0]); L.new(lp.outputs['Is Camera Ray'],mu.inputs[1])
    # visible only on the far side of the inflated hull, and only to the camera
    L.new(mu.outputs[0],mx.inputs[0]); L.new(t.outputs[0],mx.inputs[1]); L.new(e.outputs[0],mx.inputs[2]); L.new(mx.outputs[0],o.inputs[0])
    return m
INK=outline_mat()
def finish(ob,m,ol=.022):
    ob.data.materials.clear(); ob.data.materials.append(m)
    for p in ob.data.polygons: p.use_smooth=True
    if ol:
        ob.data.materials.append(INK)
        s=ob.modifiers.new('o','SOLIDIFY'); s.thickness=ol; s.offset=1; s.use_flip_normals=True; s.material_offset=1; s.use_rim=False
    return ob
def mesh(name,bm,m,ol):
    me=bpy.data.meshes.new(name); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); bm.free()
    ob=bpy.data.objects.new(name,me); sc.collection.objects.link(ob); return finish(ob,m,ol)
def ball(c,r,m,ol=.022,rot=(0,0,0)):
    bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=48,v_segments=32,radius=1)
    r=(r,r,r) if isinstance(r,(int,float)) else r
    bmesh.ops.scale(bm,vec=r,verts=bm.verts)
    ob=mesh('b',bm,m,ol); ob.location=c; ob.rotation_euler=rot; return ob
def box(c,d,m,bev=.03,ol=0):
    bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1); bmesh.ops.scale(bm,vec=d,verts=bm.verts)
    ob=mesh('x',bm,m,0); ob.location=c
    if bev:
        b=ob.modifiers.new('bv','BEVEL'); b.width=bev; b.segments=3
    return finish(ob,m,ol)
def tube(pts,radii,m,ol=.022,seg=24):
    pts=[Vector(p) for p in pts]; bm=bmesh.new(); rings=[]
    for i,(p,r) in enumerate(zip(pts,radii)):
        d=(pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]).normalized()
        a=d.orthogonal().normalized() if not rings else (prev-d*prev.dot(d)).normalized()
        prev=a; b=d.cross(a)
        rings.append([bm.verts.new(p+(a*math.cos(t)+b*math.sin(t))*r) for t in [2*math.pi*j/seg for j in range(seg)]])
    for r0,r1 in zip(rings,rings[1:]):
        for j in range(seg): bm.faces.new((r0[j],r0[(j+1)%seg],r1[(j+1)%seg],r1[j]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    return mesh('t',bm,m,ol)
def bez(p0,p1,p2,n=10): 
    p0,p1,p2=map(Vector,(p0,p1,p2))
    return [p0*(1-t)**2+p1*2*t*(1-t)+p2*t*t for t in [i/(n-1) for i in range(n)]]
# ---- street (long, along +Y)
box((0,40,-.11),(7,110,.2),mat((112,104,132),.85),0)
for s in (-1,1):
    box((s*5,40,-.04),(3,110,.2),mat((214,190,172),.8),0)
    y=-2
    while y<75:
        w=random.uniform(4,6); h=random.uniform(5,9)
        c=random.choice([(226,126,104),(240,190,128),(140,176,212),(190,142,188),(240,214,176),(132,170,150)])
        x=s*7.6
        box((x,y+w/2,h/2),(2.2,w-.08,h),mat(c,.8),.05)
        box((s*6.45,y+w/2,h+.05),(.35,w,.3),mat((255,238,218)),.05)
        z=3.4
        while z+1.2<h:
            for k in range(int((w-.6)/1.4)):
                wy=y+.9+k*1.4
                box((s*6.47,wy,z+.6),(.1,.95,1.25),mat((255,240,224)),.03)
                box((s*6.42,wy,z+.6),(.06,.75,1.05),mat((110,160,214),.15),.02)
            z+=1.8
        box((s*6.46,y+w/2,1.15),(.1,w-1,2.2),mat((92,66,108),.5),.05)
        a=box((s*6.0,y+w/2,2.55),(1.1,w-.7,.14),mat(random.choice([(226,72,92),(52,156,172),(246,176,60)])),.05)
        a.rotation_euler.y=s*.3
        y+=w
    for y in range(4,70,9):
        tube([(s*4,y,0),(s*4,y,3.3)],[.08,.06],mat((52,36,96)),.015); ball((s*4,y,3.45),.22,mat((255,222,150),.3,2),.015)
    for y in range(9,70,9):
        tube([(s*4.6,y,0),(s*4.6,y,1.5)],[.13,.1],mat((132,88,66)),.02)
        for dx,dz,r in ((0,2.1,.75),(-.35,1.75,.5),(.4,1.8,.52),(.05,2.65,.5)): ball((s*4.6+dx,y,dz),r,mat((104,174,106),.9),.03)
for y in range(1,70,5): box((0,y,0),(.16,2.2,.012),mat((250,228,160)),0)
box((0,78,4),(24,1,8),mat((214,168,176),.9),0)
# ---- light & camera
wd=bpy.data.worlds.new('w'); sc.world=wd; wd.use_nodes=True
bg=wd.node_tree.nodes['Background']; bg.inputs['Color'].default_value=lin((150,188,245)); bg.inputs['Strength'].default_value=.85
def sun(rot,c,e,a):
    l=bpy.data.lights.new('s','SUN'); l.energy=e; l.color=c; l.angle=math.radians(a)
    o=bpy.data.objects.new('s',l); sc.collection.objects.link(o); o.rotation_euler=[math.radians(v) for v in rot]
sun((52,0,-38),(1,.83,.62),3.4,4); sun((65,0,145),(.6,.7,1),1.6,8)
cam=bpy.data.cameras.new('c'); cam.lens=40; co=bpy.data.objects.new('c',cam); sc.collection.objects.link(co); sc.camera=co
co.location=(.4,-6.3,1.75); tgt=Vector((-.1,0,1.47)); co.rotation_euler=(tgt-co.location).to_track_quat('-Z','Y').to_euler()
cam.dof.use_dof=True; cam.dof.focus_distance=6.0; cam.dof.aperture_fstop=1.1
sc.render.engine='CYCLES'; sc.cycles.device='CPU'
pct=int(sys.argv[1]); sc.cycles.samples=int(sys.argv[2]); sc.cycles.use_denoising=True
sc.cycles.transparent_max_bounces=32
sc.render.resolution_x,sc.render.resolution_y,sc.render.resolution_percentage=1920,1080,pct
sc.view_settings.view_transform='Standard'
sc.render.filepath=__import__('os').path.abspath(sys.argv[3]); bpy.ops.render.render(write_still=True)
