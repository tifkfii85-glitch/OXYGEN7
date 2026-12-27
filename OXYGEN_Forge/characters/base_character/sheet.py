from PIL import Image,ImageDraw,ImageFont
from character import *
W,H=1800,1500
sheet=Image.new("RGB",(W,H),(248,246,255)); d=ImageDraw.Draw(sheet)
F=lambda n:ImageFont.load_default(size=n)
def label(x,y,t,n=26): d.text((x,y),t,font=F(n),fill="#24105C",anchor="mm")
label(W/2,35,"OXYGEN Forge - Base Character v0.4",36)
items=[("Front",{}),("3/4",{"turn":.55}),("Full turn",{"turn":1}),("Wave",{"pose":"wave","expr":"happy"}),("Run",{"pose":"run","expr":"happy","turn":.3})]
for i,(t,kw) in enumerate(items):
    sheet.paste(render(360,560,180,30,.75,**kw),(i*360,70)); label(i*360+180,640,t)
def face(expr,st=Style(),size=(257,270)):
    im=Image.new("RGB",(size[0]*3,size[1]*3),(248,246,255))
    head(Canvas(im,size[0]*1.5,135*3,.9*3),0,0,st,expr)
    return im.resize(size,Image.LANCZOS)
for i,e in enumerate(EXPR):
    sheet.paste(face(e),(i*257,680)); label(i*257+128,955,e.title())
for i,(n,col) in enumerate([("Blue","#1463F3"),("Purple","#7C3AED"),("Teal","#0E9F9A"),("Red","#E0405A")]):
    sheet.paste(render(300,460,150,15,.65,st=Style(hoodie=col)),(i*300,990)); label(i*300+150,1470,n+" hoodie")
for i,(n,c) in enumerate([("Eyes",Style.eye_color),("Brows",Style.brow_color),("Eye outline",Style.eye_outline_color),("Highlight",Style.highlight_color),("Head",Style.skin),("Face outline",Style.face_line)]):
    y=1010+i*78; d.rounded_rectangle([1300,y,1380,y+60],14,fill=c,outline="#24105C",width=2)
    d.text((1400,y+30),f"{n}  {c}",font=F(28),fill="#24105C",anchor="lm")
sheet.save("oxygen_character_sheet.png")
