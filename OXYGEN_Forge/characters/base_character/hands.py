from PIL import Image,ImageDraw,ImageFont
from character import *
im=Image.new("RGB",(1500*3,420*3),(248,246,255))
for i,n in enumerate(HANDS):
    c=Canvas(im,(i*300+150)*3,110*3,3*3)
    c.limb([(0,-34),(0,-8)],42,"#0E47AD",Style.line)
    hand(c,(0,0),90,Style(),n,1)
    c.d.text(c.p(0,92),n.title(),font=ImageFont.load_default(size=90),fill=Style.line,anchor="mm")
im.resize((1500,420),Image.LANCZOS).save("oxygen_hands.png")
