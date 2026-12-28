"""OXYGEN Forge - parametric 2.5D base character (Pillow)."""
import math
from dataclasses import dataclass, replace
from PIL import Image, ImageDraw, ImageFilter, ImageChops

@dataclass
class Style:
    eye_color:str="#260A68"; brow_color:str="#321078"; eye_outline_color:str="#260A68"
    face_line:str="#493080"
    highlight_color:str="#FFFFFF"; highlight_size:float=8; highlight_pos:tuple=(-7,-13)
    eye_shape:float=1.35
    eye_size:float=17
    brow_shape:float=4
    brow_thickness:float=12
    skin:str="#EAF5F8"; skin_shade:str="#D3E4EC"; line:str="#24105C"
    hoodie:str="#231A30"; pants:str="#1B1626"; string:str="#4FE3F5"; shoe:str="#F4F3FF"

EXPR={"neutral":((0,0,0),1,"small"),"happy":((-2,0,6),1,"smile"),"sad":((-11,6,0),.85,"frown"),
      "angry":((12,-7,-4),.8,"frown"),"surprised":((-4,-4,15),1.18,"o"),"fear":((-13,3,10),1.1,"wavy"),
      "doubt":((0,0,0),.75,"side")}

def shade(c,f):
    return tuple(int(int(c[i:i+2],16)*f) for i in (1,3,5))

class Canvas:
    def __init__(s,im,ox,oy,k):
        s.im,s.d,s.o,s.k=im,ImageDraw.Draw(im),(ox,oy),k
    def p(s,x,y): return (s.o[0]+x*s.k,s.o[1]+y*s.k)
    def oval(s,x,y,rx,ry,fill,line=None,w=4):
        a,b=s.p(x,y); s.d.ellipse([a-rx*s.k,b-ry*s.k,a+rx*s.k,b+ry*s.k],fill=fill,outline=line,width=max(1,int(w*s.k)))
    def stroke(s,pts,w,fill):
        q=[s.p(*v) for v in pts]; s.d.line(q,fill=fill,width=max(1,int(w*s.k)),joint="curve")
        r=w*s.k/2
        for x,y in (q[0],q[-1]): s.d.ellipse([x-r,y-r,x+r,y+r],fill=fill)
    def limb(s,pts,w,fill,line):
        s.stroke(pts,w+9,line); s.stroke(pts,w,fill)
    def poly(s,pts,fill,line):
        q=[s.p(*v) for v in pts]; s.d.polygon(q,fill=fill); s.d.line(q+q[:2],fill=line,width=max(1,int(4.5*s.k)),joint="curve")

HANDS={
 "relaxed":[((34,-14),-6,21),((37,1),2,23),((34,16),10,19),((12,-20),-48,19)],
 "open":[((34,-15),-20,28),((38,1),0,31),((34,17),20,27),((13,-21),-68,25)],
 "fist":[((33,-14),0,3),((35,1),0,3),((33,15),0,3),((17,-19),38,17)],
 "point":[((35,-14),-3,33),((34,2),0,3),((32,16),0,3),((17,-19),40,18)],
 "hold":[((32,-14),38,21),((35,1),44,21),((32,15),50,19),((16,-22),4,24)],
}

def hand(c,wrist,angle,st,shape="relaxed",flip=1):
    """Chunky stylized fingers and thumb."""
    k=1.08
    def at(f,side):
        a=math.radians(angle)
        return (wrist[0]+k*(f*math.cos(a)-side*flip*math.sin(a)),wrist[1]+k*(f*math.sin(a)+side*flip*math.cos(a)))
    c.limb([at(-8,0),at(14,0)],27,st.skin,st.line)
    digits=[]
    for (f,side),da,l in HANDS[shape]:
        r=math.radians(da); digits.append([at(f,side),at(f+l*math.cos(r),side+l*math.sin(r))])
    palm=[at(f,s_) for f,s_ in ((10,-15),(20,-20),(34,-17),(38,0),(34,19),(20,20),(10,13))]
    c.stroke(palm+palm[:1],11,st.line)
    for d in digits[:3]: c.limb(d,15*k,st.skin,st.line)
    q=[c.p(*v) for v in palm]; c.d.polygon(q,fill=st.skin)
    for d in digits[:3]:
        b_,t_=d; c.stroke([b_,(b_[0]+(t_[0]-b_[0])*.25,b_[1]+(t_[1]-b_[1])*.25)],15*k,st.skin)
    c.limb(digits[3],16*k,st.skin,st.line)
    c.stroke([at(14,-9),digits[3][0]],14,st.skin)

def soft_head(c,cx,cy,st,rx=118,ry=114):
    """Soft round head with gradient shading and purple outline."""
    def shape(x,y,a,b,n=2.0):
        return [c.p(x+a*math.copysign(abs(math.cos(t))**(2/n),math.cos(t)),y+b*math.copysign(abs(math.sin(t))**(2/n),math.sin(t)))
                for t in (i*math.pi/90 for i in range(180))]
    def mask(pts):
        m=Image.new("L",c.im.size,0); ImageDraw.Draw(m).polygon(pts,fill=255); return m
    c.d.polygon(shape(cx,cy,rx+6.5,ry+6.5),fill=st.face_line)
    inside=mask(shape(cx,cy,rx,ry))
    c.im.paste(st.skin_shade,(0,0),inside)
    lit=mask(shape(cx-15,cy-17,rx-9,ry-8)).filter(ImageFilter.GaussianBlur(14*c.k))
    c.im.paste(st.skin, (0,0), ImageChops.multiply(lit,inside))
    c.stroke([(cx+rx*.62,cy+ry*.68),(cx+rx*.82,cy+ry*.43),(cx+rx*.9,cy+ry*.12)],6,"#FFFFFF")

def eye(c,x,y,st,open_,sx):
    rx=st.eye_size*sx; ry=st.eye_size*st.eye_shape*open_
    c.oval(x,y,rx+3.5,ry+3.5,st.eye_outline_color)
    c.oval(x,y,rx,ry,st.eye_color)
    hx,hy=st.highlight_pos
    c.oval(x+hx*sx,y+hy*open_,st.highlight_size*sx,st.highlight_size,st.highlight_color)

def head(c,cx,cy,st,expr="neutral",turn=0.0):
    (bi,bo,lift),open_,mouth=EXPR[expr]
    soft_head(c,cx,cy,st)
    fx=cx+turn*48
    for s in (-1,1):
        sx=1-max(0,s*turn)*.35
        ex=fx+s*43*(1-abs(turn)*.2); ey=cy+10
        o=open_*(.6 if expr=="doubt" and s<0 else 1)
        eye(c,ex,ey,st,o,sx)
        top=ey-st.eye_size*st.eye_shape*o-18-lift-(11 if expr=="doubt" and s>0 else 0)
        c.stroke([(ex-s*22*sx,top+bi),(ex,top+(bi+bo)/2-st.brow_shape),(ex+s*22*sx,top+bo)],st.brow_thickness,st.brow_color)
    my=cy+62
    if mouth=="o": c.oval(fx,my+6,10,14,st.eye_color,st.line)
    else:
        pts={"small":[(-13,0),(0,5),(13,0)],"smile":[(-24,-4),(-12,8),(0,11),(12,8),(24,-4)],
             "frown":[(-17,8),(0,0),(17,8)],"wavy":[(-20,5),(-10,0),(0,5),(10,0),(20,5)],
             "side":[(-8,5),(8,4),(19,-2)]}[mouth]
        c.stroke([(fx+x,my+y) for x,y in pts],6,st.line)

POSES={
 "stand":{-1:((-105,352),(-112,430),95,(-36,535),(-38,625)),1:((105,352),(112,430),85,(36,535),(38,625))},
 "wave":{-1:((-105,352),(-112,430),95,(-36,535),(-38,625)),1:((158,325),(180,248),-88,(36,535),(38,625))},
 "run":{-1:((-128,335),(-92,270),-60,(-55,505),(-24,570)),1:((112,358),(142,405),55,(46,538),(56,628))},
}

def character(c,st=Style(),expr="neutral",pose="stand",turn=0.0):
    L=st.line; hd=st.hoodie; dark=shade(hd,.72); light=tuple(int(v+(255-v)*.28) for v in shade(hd,1))
    P=POSES[pose]
    c.oval(0,655,135,18,(214,207,238))
    for s in (-1,1):
        _,_,_,knee,ank=P[s]
        c.limb([(s*30,445),knee,ank],34,st.pants,L)
        c.oval(ank[0]+s*8+turn*12,ank[1]+16,36,22,st.shoe,L)
        c.stroke([(ank[0]+s*8-22,ank[1]+25),(ank[0]+s*8+22,ank[1]+25)],6,hd)
    c.oval(-turn*25,262,96,44,dark,L)
    c.limb([(0,228),(0,262)],38,st.skin_shade,L)
    c.poly([(-42,252),(-78,268),(-86,300),(-66,450),(66,450),(86,300),(78,268),(42,252),(0,274)],hd,L)
    c.poly([(30,285),(78,292),(64,440),(36,440)],dark,dark)
    c.stroke([(-64,447),(64,447)],22,dark)
    c.poly([(-42,372),(42,372),(56,422),(-56,422)],dark,L)
    c.stroke([(-64,300),(-54,372)],9,light); c.stroke([(-52,393),(-55,412)],7,light)
    c.stroke([(48,345),(30,362)],4,dark); c.stroke([(-20,436),(8,430),(30,437)],4,dark)
    c.poly([(-58,258),(-8,292),(0,274),(-42,246)],hd,L); c.poly([(58,258),(8,292),(0,274),(42,246)],dark,L)
    for x,y,r in ((34,337,15),(54,314,7),(51,357,4)):
        c.oval(x,y,r,r,None,st.string,5 if r>10 else 3.5)
    for s in (-1,1):
        c.limb([(s*17,283),(s*25,308),(s*20,344)],7,st.string,L); c.limb([(s*20,344),(s*20,359)],12,st.string,L)
        el,wr,ang,_,_=P[s]; sh=(s*66,288)
        c.limb([sh,el,wr],40,hd,L)
        c.stroke([(sh[0]+(el[0]-sh[0])*.2-7,sh[1]+(el[1]-sh[1])*.2),(sh[0]+(el[0]-sh[0])*.72-7,sh[1]+(el[1]-sh[1])*.72)],8,light)
        c.stroke([(el[0]-s*4,el[1]-10),(el[0]+s*6,el[1]+2)],4,dark)
        cuff=(wr[0]+(el[0]-wr[0])*.18,wr[1]+(el[1]-wr[1])*.18)
        c.limb([cuff,wr],42,dark,L)
        hand(c,wr,ang,st,"open" if pose=="wave" and s>0 else ("fist" if pose=="run" else "relaxed"),s)
    head(c,turn*8,128,st,expr,turn)

def render(w,h,x,y,k,ss=3,bg=(248,246,255),**kw):
    im=Image.new("RGB",(w*ss,h*ss),bg)
    character(Canvas(im,x*ss,y*ss,k*ss),**kw)
    return im.resize((w,h),Image.LANCZOS)
