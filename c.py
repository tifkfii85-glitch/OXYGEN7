import subprocess,math
from PIL import Image
src=open('r.py').read().split('def frame(t):')[0]
src=src.replace('ph=t*2*math.pi*1.6','ph=0').replace('blink=(t%2.6)>2.48','blink=(t%2.6)>2.45').replace('bob=abs(math.sin(ph))*22','bob=math.sin(t*3)*3')
exec(src)
bg=Image.open('bg.png').convert('RGBA')
def fr(t,z):
    layer=Image.new('RGBA',(W*S,H*S),(0,0,0,0)); hero(layer,t)
    im=bg.copy(); im.alpha_composite(layer.resize((1920,1080),Image.LANCZOS))
    w,h=1920/z,1080/z; x,y=(1920-w)/2,(1080-h)*.55
    return im.convert('RGB').resize((1280,720),Image.LANCZOS,box=(x,y,x+w,y+h))
fr(0,1).save('blue_hero_2_5d.png')
p=subprocess.Popen('ffmpeg -y -loglevel error -f rawvideo -pix_fmt rgb24 -s 1280x720 -r 30 -i - -c:v libx264 -crf 18 -preset veryfast -pix_fmt yuv420p tmp.mp4'.split(),stdin=subprocess.PIPE)
for i in range(150): p.stdin.write(fr(i/30,1+.12*(i/149)).tobytes())
p.stdin.close(); assert p.wait()==0
import os; os.rename('tmp.mp4','blue_hero_2_5d.mp4')
