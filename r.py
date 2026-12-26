import math,random,subprocess,sys
from PIL import Image,ImageDraw,ImageFilter
W,H,S=1280,720,2
FPS,DUR=30,8
HZ,F,CAM=300,700,2.2
INK=(36,20,78)
def P(x,y,z): return ((W/2+F*x/z)*S,(HZ+F*(CAM-y)/z)*S)
def mix(a,b,t): return tuple(int(a[i]+(b[i]-a[i])*t) for i in range(3))
HAZE=(255,218,190)
def fog(c,z): return mix(c,HAZE,min(.85,max(0,(z-8)/80)))
random.seed(4)
cols=[(214,122,108),(232,186,130),(143,170,200),(183,140,180),(232,205,170),(128,160,150)]
B=[[(random.uniform(5.5,9),random.choice(cols)) for i in range(12)] for s in (0,1)]
L,N=7.0,12
sky=Image.new('RGB',(W*S,H*S))
d=ImageDraw.Draw(sky)
for y in range(H*S): d.line([(0,y),(W*S,y)],fill=mix((92,150,230),HAZE,min(1,y/(HZ*S))))
for x,y,r in [(250,90,40),(300,75,55),(360,95,38),(930,130,30),(970,115,45),(1015,132,28)]:
    d.ellipse([(x-r)*S,(y-r)*S,(x+r)*S,(y+r)*S],fill=(255,244,235))
def quad(d,pts,c,o=None):
    d.polygon([P(*p) for p in pts],fill=c)
    if o: d.line([P(*p) for p in pts+[pts[0]]],fill=o,width=2*S)
def street(t):
    im=sky.copy(); d=ImageDraw.Draw(im); dist=t*5.0
    d.rectangle([0,HZ*S,W*S,H*S],fill=HAZE)
    off=dist%L; k0=int(dist//L)
    for i in range(16,-2,-1):
        z0=i*L+off; z1=z0+L   # camera runs backward: world recedes
        k=i-k0
        if z1<=1.3: continue
        a,b=max(z0,1.2),z1
        m=(a+b)/2
        quad(d,[(-9,0,a),(9,0,a),(9,0,b),(-9,0,b)],fog((196,170,160),m))
        quad(d,[(-3.6,0,a),(3.6,0,a),(3.6,0,b),(-3.6,0,b)],fog((92,84,112),m))
        for dz in (0,3.5):
            u,v=max(1.2,z0+dz),z0+dz+1.8
            if v>1.2: quad(d,[(-.08,0,u),(.08,0,u),(.08,0,v),(-.08,0,v)],fog((245,226,160),m))
        for s,sg in ((0,-1),(1,1)):
            h,c=B[s][k%12]; x=sg*6.5
            ink=fog(INK,m)
            quad(d,[(x,0,a),(x,h,a),(x,h,b),(x,0,b)],fog(mix(c,(60,30,80),.15*s),m),ink)
            quad(d,[(x,h,a),(x,h+.35,a),(x,h+.35,b),(x,h,b)],fog((250,235,215),m),ink)
            if z0>=1.2: quad(d,[(x,0,z0),(x,h,z0),(x+sg*5,h,z0),(x+sg*5,0,z0)],fog(mix(c,INK,.3),z0),ink)
            for wy in (3,4.8,6.6):
                if wy+1>h: break
                for q in (1,3.2,5.4):
                    u,v=z0+q,z0+q+1.1
                    if u>1.2: quad(d,[(x,wy,u),(x,wy+1.1,u),(x,wy+1.1,v),(x,wy,v)],fog((120,170,215),m),ink)
            u,v=max(1.2,z0+.6),z0+6.4
            if v>1.2:
                quad(d,[(x,0,u),(x,1.9,u),(x,1.9,v),(x,0,v)],fog((78,60,100),m),ink)
                quad(d,[(x,2.4,u),(x,1.8,u),(x-sg*.9,1.8,v),(x-sg*.9,1.8,u)] if False else [(x,2.5,u),(x-sg*.9,1.9,u),(x-sg*.9,1.9,v),(x,2.5,v)],fog([(222,70,90),(60,150,170),(240,170,60)][k%3],m),ink)
        if z0>1.5:
            for sg in (-1,1):
                x=sg*4.3
                d.line([P(x,0,z0),P(x,4,z0)],fill=fog(INK,z0),width=max(1,int(F*.13/z0*S)))
                cx,cy=P(x,4.1,z0); r=F*.25/z0*S
                d.ellipse([cx-r,cy-r,cx+r,cy+r],fill=fog((255,236,170),z0),outline=fog(INK,z0),width=2*S)
    return im
# hero, local units: feet at (0,0), y up
SK,BL,BL2,PU,TE,BK,WH=(214,230,255),(34,112,232),(76,190,255),(128,66,214),(66,214,230),(36,32,54),(245,246,255)
def hero(im,t):
    d=ImageDraw.Draw(im)
    ph=t*2*math.pi*1.6
    bob=abs(math.sin(ph))*22
    cx=W/2+math.sin(ph)*8; gy=668
    def q(x,y,b=True): return ((cx+x)*S,(gy-y-(bob if b else 0))*S)
    sh=1-bob/70
    ov=Image.new('L',im.size,0); ImageDraw.Draw(ov).ellipse([(cx-105*sh)*S,(gy-16)*S,(cx+105*sh)*S,(gy+20)*S],fill=110)
    im.paste((40,20,60),(0,0),ov)
    def limb(pts,w,c):
        for col,wd in ((INK,w+10),(c,w)):
            p=[q(*v) for v in pts]
            d.line(p,fill=col,width=int(wd*S),joint='curve')
            for x,y in p:
                r=wd*S/2; d.ellipse([x-r,y-r,x+r,y+r],fill=col)
    def poly(pts,c):
        p=[q(*v) for v in pts]; d.polygon(p,fill=c); d.line(p+p[:2],fill=INK,width=5*S,joint='curve')
    def oval(x,y,rx,ry,c,o=5):
        a,b=q(x,y); d.ellipse([a-rx*S,b-ry*S,a+rx*S,b+ry*S],fill=c,outline=INK if o else None,width=o*S)
    lift={s:max(0,math.sin(ph+(0 if s<0 else math.pi))) for s in (-1,1)}
    for s in sorted((-1,1),key=lambda s:lift[s]):
        l=lift[s]
        hip=(s*30,155); knee=(s*(36+8*l),88+38*l); foot=(s*(34-6*l),22+80*l)
        limb([hip,knee,foot],40,BK)
        limb([(s*45,108+30*l),(s*47,80+32*l)],14,(62,56,88))
        fx,fy=foot; g=1-.15*l
        oval(fx,fy-4,36*g,24*g,WH); oval(fx,fy+5,28*g,15*g,BK,3)
        limb([(fx-15,fy+7),(fx+15,fy+7)],5,TE); limb([(fx-22,fy-19),(fx+22,fy-19)],5,PU)
    # hood behind
    oval(0,296,92,45,BK)
    poly([(-68,300),(68,300),(62,155),(-62,155)],BK)
    limb([(-56,160),(56,160)],22,PU)
    poly([(-38,212),(38,212),(50,178),(-50,178)],(48,42,70))
    for s in (-1,1):
        a=lift[-s]
        sho=(s*66,276); el=(s*(108-14*a),222+18*a); hd=(s*(98-52*a),178+90*a)
        limb([sho,el,hd],34,BK); limb([sho,el],8,PU)
        mx,my=el[0]+(hd[0]-el[0])*.75,el[1]+(hd[1]-el[1])*.75
        limb([(mx,my),hd],36,PU)
        oval(hd[0],hd[1],22,22,SK)
        sw=math.sin(ph*2+s)*9
        limb([(s*20,292),(s*24+sw,240)],5,TE); limb([(s*24+sw,240),(s*25+sw,225)],10,TE)
    hy=385; tilt=math.sin(ph)*4
    def spikes(pts,c):
        poly([(x+(tilt if y>60 else 0),hy+y+(math.sin(ph*2)*5 if y>100 else 0)) for x,y in pts],c)
    spikes([(-98,-5),(-128,45),(-100,45),(-124,105),(-78,90),(-80,150),(-35,118),(0,168),(22,122),(72,158),(68,108),(125,118),(96,70),(128,38),(96,0),(0,40)],BL)
    for s in (-1,1): oval(s*94,hy-12,17,22,SK)
    oval(0,hy,96,92,SK)
    spikes([(-94,18),(-100,70),(-55,108),(-60,82),(-5,128),(0,102),(55,134),(45,100),(98,90),(95,20),(70,55),(40,48),(48,70),(-5,52),(-40,62),(-55,42),(-70,50)],BL)
    spikes([(-48,80),(0,112),(-4,90),(40,116),(26,82),(-10,70)],BL2)
    blink=(t%2.6)>2.48
    for s in (-1,1):
        ex,ey=s*37,hy-12
        if blink: limb([(ex-17,ey),(ex+17,ey)],6,INK)
        else:
            oval(ex,ey,19,23,(24,30,130),4); oval(ex,ey-5,12,13,(40,110,240),0)
            oval(ex-6,ey+9,6,7,(255,255,255),0)
        limb([(ex-s*20,hy+17),(ex+s*20,hy+29)],11,(20,18,60))
    a,b=q(0,hy-52)
    d.arc([a-24*S,b-22*S,a+24*S,b+8*S],25,155,fill=INK,width=6*S)
def frame(t):
    im=street(t); hero(im,t)
    return im.resize((W,H),Image.LANCZOS)
if len(sys.argv)>1:
    for i,t in enumerate((0.16,2.5,5.3)): frame(t).save(f't{i}.png')
else:
    p=subprocess.Popen(f'ffmpeg -y -loglevel error -f rawvideo -pix_fmt rgb24 -s {W}x{H} -r {FPS} -i - -c:v libx264 -crf 18 -preset veryfast -pix_fmt yuv420p tmp.mp4'.split(),stdin=subprocess.PIPE)
    for i in range(FPS*DUR): p.stdin.write(frame(i/FPS).tobytes())
    p.stdin.close(); assert p.wait()==0
    import os; os.rename('tmp.mp4','blue_hero_running.mp4')
