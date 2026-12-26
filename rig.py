import math,subprocess,sys,os
from PIL import Image,ImageDraw
W,H,S=1280,720,2
INK=(36,20,78);SK=(226,236,255);BL=(34,112,232);BL2=(76,190,255);PU=(128,66,214);TE=(66,214,230);BK=(40,36,60);PN=(30,27,48);WH=(245,246,255)
CX,GY=640,668
class C:
    def __init__(s,bob=0):
        s.im=Image.new('RGBA',(W*S,H*S),(0,0,0,0)); s.d=ImageDraw.Draw(s.im); s.bob=bob
    def q(s,p): return ((CX+p[0])*S,(GY-p[1])*S)
    def cap(s,a,b,w,c,o=4):           # outlined capsule
        for col,wd in ((INK,w+2*o),(c,w)):
            A,B=s.q(a),s.q(b); r=wd*S/2
            s.d.line([A,B],fill=col,width=int(wd*S))
            for x,y in (A,B): s.d.ellipse([x-r,y-r,x+r,y+r],fill=col)
    def line(s,pts,w,c): 
        for a,b in zip(pts,pts[1:]): s.cap(a,b,w,c,0)
    def poly(s,pts,c):
        p=[s.q(v) for v in pts]; s.d.polygon(p,fill=c); s.d.line(p+p[:2],fill=INK,width=5*S,joint='curve')
    def oval(s,p,rx,ry,c,o=5):
        x,y=s.q(p); s.d.ellipse([x-rx*S,y-ry*S,x+rx*S,y+ry*S],fill=c,outline=INK if o else None,width=o*S)
def pol(p,ang,l,side):   # angle from straight down, positive = away from body
    a=math.radians(ang); return (p[0]+side*math.sin(a)*l, p[1]-math.cos(a)*l)
def lerp(a,b,t): return a+(b-a)*t
def mid(a,b,t): return (lerp(a[0],b[0],t),lerp(a[1],b[1],t))
def hand(c,wr,ang,side,curl,spread):
    # curl: thumb,index,middle,pinky  0=open 1=closed
    base=pol(wr,ang,18,side)
    def finger(off,fa,l,cu,w):
        root=pol(pol(wr,ang,30,side),ang+90,off,side)
        k=pol(root,ang+fa,l*(1-.45*cu),side)
        tip=pol(k,ang+fa-cu*150,l*(.9-.35*cu),side)
        c.cap(root,k,w,SK,3.5); c.cap(k,tip,w-1,SK,3.5); c.cap(mid(root,k,.55),k,w-1,SK,0)
    for i,off,fa in ((3,13,1),(2,0,0),(1,-13,-1)):
        finger(off,fa*spread,23,curl[i],13)
    c.oval(base,21,21,SK,4)
    tr=pol(base,ang-90,13,side)
    k=pol(tr,ang-lerp(62,5,curl[0]),18,side); tip=pol(k,ang-lerp(45,-75,curl[0]),14,side)
    c.cap(tr,k,15,SK,3.5); c.cap(k,tip,13,SK,3.5); c.cap(mid(tr,k,.5),k,13,SK,0)
def arm(c,side,p):
    sh,el,wrist,curl,spread=p
    S_=(side*62,270); E=pol(S_,sh,66,side); Wp=pol(E,sh+el,60,side)
    c.cap(S_,E,36,BK); c.cap(E,Wp,32,BK)
    c.cap(mid(S_,E,.0),E,7,PU,0)
    c.oval(E,15,15,BK,0); c.cap(mid(E,Wp,.2),mid(E,Wp,.05),7,PU,0)
    hand(c,Wp,sh+el+wrist,side,curl,spread)
    c.cap(mid(E,Wp,.74),mid(E,Wp,.98),33,PU)
def leg(c,side,lift):
    hip=(side*30,160); knee=(side*(35+10*lift),92+22*lift); foot=(side*(36-2*lift),30+45*lift)
    c.cap(hip,knee,42,PN); c.cap(knee,foot,38,PN); c.oval(knee,17,17,PN,0); c.cap(hip,mid(hip,knee,.8),34,PN,0)
    x,y=foot
    c.oval((x+side*4,y-10),37,23,WH); c.oval((x+side*2,y-1),27,14,BK,3)
    c.cap((x-12,y+2),(x+14,y+2),5,TE,0); c.cap((x-22,y-24),(x+28,y-24),6,PU,0)
def draw(R,L,t,blink,mouth,brow,tilt,lifts=(0,0)):
    c=C()
    breathe=math.sin(t*2.6)*2.5
    leg(c,-1,lifts[0]); leg(c,1,lifts[1])
    b=breathe
    c.oval((0,292+b),88,42,BK)
    c.poly([(-66,292+b),(-42,306+b),(42,306+b),(66,292+b),(60,148),(-60,148)],BK)
    c.cap((-54,152),(54,152),22,PU)
    c.poly([(-36,210),(36,210),(48,176),(-48,176)],(50,44,74))
    for s in (-1,1):
        sw=math.sin(t*3+s)*4
        c.cap((s*19,290+b),(s*23+sw,240),4,TE,3); c.cap((s*23+sw,240),(s*24+sw,226),9,TE,3)
    # head
    hx,hy=tilt*1.2,385+b
    def rot(x,y):
        a=math.radians(tilt); return (hx+x*math.cos(a)-y*math.sin(a), hy+x*math.sin(a)+y*math.cos(a))
    DK,HI=(24,76,180),(130,215,255)
    def quad(a,m,b,n=14):
        return [tuple(a[i]*(1-u)**2+2*m[i]*u*(1-u)+b[i]*u*u for i in (0,1)) for u in [k/n for k in range(n+1)]]
    def lock(a,c1,tip,c2,b,col,shine=True):
        sw=math.sin(t*3+tip[0]*.03)*2.5
        tp=(tip[0]+sw,tip[1]+sw*.5)
        c.poly([rot(*p) for p in quad(a,c1,tp)+quad(tp,c2,b)[1:]],col)
        if shine:
            m=((a[0]+b[0])/2,(a[1]+b[1])/2); k=((c1[0]+c2[0])/2,(c1[1]+c2[1])/2)
            c.line([rot(*p) for p in quad(m,k,tp)[4:12]],5,HI if col==BL2 else BL2)
    # back layer (behind head)
    for s in (-1,1):
        lock((s*60,-30),(s*125,-25),(s*122,8),(s*105,8),(s*92,18),DK,False)
        lock((s*75,0),(s*130,15),(s*135,62),(s*115,45),(s*85,55),DK,False)
        lock((s*80,30),(s*130,70),(s*112,118),(s*95,90),(s*45,85),DK,False)
    c.poly([rot(x*104,8+y*104) for x,y in [(math.cos(k*math.pi/24),math.sin(k*math.pi/24)) for k in range(25)]],DK)
    for s in (-1,1): c.oval(rot(s*94,-12),17,22,SK)
    c.oval(rot(0,0),96,92,SK)
    # crown
    cap=[(-97,12)]+quad((-97,12),(-108,108),(0,116))+quad((0,116),(108,108),(97,12))+quad((97,12),(88,48),(62,48))+quad((62,48),(10,68),(-30,76))+quad((-30,76),(-82,70),(-97,12))
    c.poly([rot(*p) for p in cap],BL)
    # swept-up quiff, back to front
    lock((20,95),(95,150),(128,122),(105,112),(92,62),BL)
    lock((-10,100),(40,190),(100,172),(68,155),(70,85),BL)
    lock((-55,88),(-55,185),(35,192),(5,162),(45,92),BL2)
    lock((-85,60),(-135,120),(-92,168),(-85,120),(-20,100),BL)
    lock((70,82),(20,172),(-112,150),(-55,135),(-72,66),BL)
    lock((86,62),(48,150),(-98,104),(-30,112),(-36,66),BL2)
    lock((94,40),(90,112),(-42,66),(20,90),(14,56),BL)
    lock((-58,70),(-92,82),(-100,40),(-82,58),(-80,42),BL,False)
    # side locks
    for s in (-1,1):
        lock((s*66,66),(s*108,55),(s*94,-4),(s*86,28),(s*80,40),BL,False)
    for s in (-1,1):
        x=s*37
        if blink: c.line([rot(x-17,-12),rot(x,-17),rot(x+17,-12)],7,INK)
        else:
            c.oval(rot(x,-12),18,22,(24,30,130),4); c.oval(rot(x,-17),11,12,(40,110,240),0); c.oval(rot(x-6,-3),6,7,(255,255,255),0)
        c.cap(rot(x-s*20,17+brow*8),rot(x+s*20,29+brow),11,(20,18,60),0)
    if mouth>.15:
        o=rot(0,-55); c.oval(o,15+mouth*5,5+mouth*13,(96,30,80),4)
    else:
        c.line([rot(x,-55+.012*x*x-4) for x in (-22,-11,0,11,22)],6,INK)
    for side,p in ((-1,R),(1,L)): arm(c,side,p)
    return c.im
O,F=[0,0,0,0],[.9,1,1,1]; REL=[.15,.2,.25,.3]
rest=(14,4,0,REL,6)
#        shoulder, elbow, wrist, curls, spread
keys=[ # time, left-of-screen arm, right arm, mouth, brow, tilt
 (0.0, rest,rest,0,0,0),
 (0.7, rest,rest,0,0,0),
 (1.4, rest,(75,95,0,O,14),.8,1,5),      # wave
 (3.2, rest,(75,95,0,O,14),.8,1,5),
 (3.9, (72,18,0,[.8,0,1,1],0),rest,0,-.3,-4),   # point
 (5.0, (72,18,0,[.8,0,1,1],0),rest,0,-.3,-4),
 (5.7, rest,(48,-138,-5,[0,1,1,1],0),.5,.8,4),   # thumbs up
 (6.9, rest,(48,-138,-5,[0,1,1,1],0),.5,.8,4),
 (7.6, (40,-112,0,F,0),(55,125,-20,[0,0,0,1],12),0,-.5,-3), # fist + three fingers
 (8.8, (40,-112,0,F,0),(55,125,-20,[0,0,0,1],12),0,-.5,-3),
 (9.6, rest,rest,0,0,0),(10.0,rest,rest,0,0,0)]
def ip(a,b,u):
    if isinstance(a,(tuple,list)): return type(a)(ip(x,y,u) for x,y in zip(a,b))
    return lerp(a,b,u)
def pose(t):
    for k0,k1 in zip(keys,keys[1:]):
        if k0[0]<=t<=k1[0]:
            u=(t-k0[0])/(k1[0]-k0[0]); u=u*u*(3-2*u)
            R,L,m,br,tl=ip(list(k0[1:]),list(k1[1:]),u)
            if 1.4<t<3.2: L=(L[0],L[1]+25*math.sin((t-1.4)*11),L[2]+12*math.sin((t-1.4)*11-.8),L[3],L[4])
            return R,L,m,br,tl
def fr(t,bg):
    R,L,m,br,tl=pose(t)
    layer=draw(R,L,t,(t%2.7)>2.55,m,br,tl).resize((1920,1080),Image.LANCZOS)
    im=bg.copy()
    sh=Image.new('L',(1920,1080),0); ImageDraw.Draw(sh).ellipse([800,975,1120,1030],fill=100)
    im.paste((40,20,60,255),(0,0),sh); im.alpha_composite(layer)
    return im.convert('RGB').resize((1280,720),Image.LANCZOS)
bg=Image.open('bg.png').convert('RGBA')
if len(sys.argv)>1:
    sheet=Image.new('RGB',(1920,720))
    for i,t in enumerate((0,2.2,4.4,6.2,8.2,3.55)):
        sheet.paste(fr(t,bg).crop((320,0,960,720)).resize((640,720)).resize((640,720)),((i%3)*640,(i//3)*720)) if False else None
        sheet=sheet if i else Image.new('RGB',(1920,1440))
        sheet.paste(fr(t,bg).crop((320,0,960,720)),((i%3)*640,(i//3)*720))
    sheet.save('rig_sheet.png')
else:
    p=subprocess.Popen('ffmpeg -y -loglevel error -f rawvideo -pix_fmt rgb24 -s 1280x720 -r 30 -i - -c:v libx264 -crf 18 -preset veryfast -pix_fmt yuv420p tmp.mp4'.split(),stdin=subprocess.PIPE)
    for i in range(300): p.stdin.write(fr(i/30,bg).tobytes())
    p.stdin.close(); assert p.wait()==0
    os.rename('tmp.mp4','blue_hero_rig.mp4')
