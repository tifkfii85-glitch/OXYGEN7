"""شخصية 2.5D (لوح شفاف) جوه مشهد Blender 3D: منظور وضل واختفاء ورا العناصر."""
import sys,os,math,subprocess,tempfile
from PIL import Image
FPS,N=24,96
test=len(sys.argv)>1
FRAMES=[10,40,85] if test else range(N)
tmp=tempfile.mkdtemp()
# 1) sprites from the rig
rig={'__name__':'rig'}
exec(open('rig.py').read().split("bg=Image.open")[0],rig)
def smooth(u): u=min(1,max(0,u)); return u*u*(3-2*u)
def state(i):
    t=i/FPS; walk=smooth(t/2.6); moving=1-smooth((t-2.3)/.4); ph=t*2*math.pi*1.7
    lifts=(max(0,math.sin(ph))*.75*moving, max(0,-math.sin(ph))*.75*moving)
    arm=lambda s:(14+6*math.sin(ph*1+s)*moving, 4+14*max(0,s*math.sin(ph))*moving, 0, rig['REL'], 6)
    R,L=arm(1),arm(-1)
    w=smooth((t-2.7)/.45)
    wave=(75, 95+25*math.sin(t*11), 12*math.sin(t*11-.8), [0,0,0,0], 14)
    L=rig['ip'](L,wave,w)
    bob=abs(math.sin(ph))*.05*moving
    pos=(-1.9+2.0*walk, 2.8-2.9*walk)
    return t,R,L,w,lifts,bob,pos
for i in FRAMES:
    t,R,L,w,lifts,bob,pos=state(i)
    im=rig['draw'](R,L,t,(t%2.7)>2.55,.7*w,w,4*w,lifts)
    im.crop((680,0,1880,1400)).resize((600,700),Image.LANCZOS).save(f'{tmp}/s{i:03}.png')
# 2) the 3D scene from bg.py
import bpy
argv=sys.argv; sys.argv=['bg','100','16','x.png']
g={'__name__':'bg'}
exec(open('bg.py').read().split("sc.render.engine")[0],g)
sys.argv=argv
sc,box,ball,mat=g['sc'],g['box'],g['ball'],g['mat']
# kiosk the hero walks behind
box((-1.42,.8,.62),(1.0,.55,1.24),mat((232,112,86),.6),.06,.02)
box((-1.42,.8,1.29),(1.16,.7,.12),mat((255,234,204),.6),.04,.018)
box((-1.42,.515,.62),(.7,.03,.7),mat((72,160,176),.4),.02,.01)
PPU=261.0
me=bpy.data.meshes.new('hero')
w,h=600/PPU,700/PPU; low=-(700-668)/PPU
me.from_pydata([(-w/2,0,low),(w/2,0,low),(w/2,0,low+h),(-w/2,0,low+h)],[],[(0,1,2,3)])
uv=me.uv_layers.new()
for k,c in enumerate([(0,0),(1,0),(1,1),(0,1)]): uv.data[k].uv=c
hero=bpy.data.objects.new('hero',me); sc.collection.objects.link(hero)
m=bpy.data.materials.new('sprite'); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']
tx=nt.nodes.new('ShaderNodeTexImage'); tx.extension='CLIP'
dim=nt.nodes.new('ShaderNodeVectorMath'); dim.operation='SCALE'; dim.inputs[3].default_value=.45
nt.links.new(tx.outputs['Color'],dim.inputs[0])
nt.links.new(dim.outputs[0],b.inputs['Base Color'])          # part reacts to scene light
nt.links.new(tx.outputs['Color'],b.inputs['Emission Color']) # part keeps the drawn colour
b.inputs['Emission Strength'].default_value=.55
b.inputs['Specular IOR Level'].default_value=0; b.inputs['Roughness'].default_value=1
nt.links.new(tx.outputs['Alpha'],b.inputs['Alpha'])
me.materials.append(m)
sc.render.engine='CYCLES'; sc.cycles.device='CPU'; sc.cycles.samples=16; sc.cycles.use_denoising=True
sc.cycles.transparent_max_bounces=32; sc.render.use_persistent_data=True
sc.render.resolution_x,sc.render.resolution_y,sc.render.resolution_percentage=960,540,100
sc.view_settings.view_transform='Standard'
cam=sc.camera; cam.data.dof.aperture_fstop=1.8
start=cam.location.copy()
for i in FRAMES:
    t,R,L,wv,lifts,bob,pos=state(i)
    old=tx.image
    tx.image=bpy.data.images.load(f'{tmp}/s{i:03}.png')
    if old: bpy.data.images.remove(old)
    hero.location=(pos[0],pos[1],bob)
    u=smooth(i/(N-1))
    cam.location=(start.x-.35*u,start.y+.2*u,start.z)
    cam.data.dof.focus_distance=(hero.location-cam.location).length
    sc.render.filepath=f'{tmp}/f{i:03}.png'; bpy.ops.render.render(write_still=True)
    print('frame',i,flush=True)
if test:
    sheet=Image.new('RGB',(960,1620))
    for k,i in enumerate(FRAMES): sheet.paste(Image.open(f'{tmp}/f{i:03}.png').convert('RGB'),(0,540*k))
    sheet.save('blue_hero_integrated_test.png')
else:
    subprocess.run(['ffmpeg','-y','-loglevel','error','-framerate',str(FPS),'-i',f'{tmp}/f%03d.png','-c:v','libx264','-crf','18','-pix_fmt','yuv420p','blue_hero_integrated.mp4'],check=True)
