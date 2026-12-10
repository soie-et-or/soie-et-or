"""Look pin in Soie et Or style on the Mytheresa product-photo grey. usage: make_lookboard.py spec.json
spec: {"out","title","italic","tagline":[l1,l2],"cta","items":[{"code","x","y","w","label","brand"}]}"""
import json, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
F='/home/claude/soie-et-or/tools/fonts/'; import os; SRC=os.environ.get('LOOK_SRC','/home/claude/out/lookboard/src/')
W,H=1000,1500; BG=(239,240,242)
s=json.load(open(sys.argv[1]))
_bgs=[Image.open(SRC+it['code']+'.jpg').convert('RGB').getpixel((2,2)) for it in s['items']]
BG=tuple(round(sum(c[i] for c in _bgs)/len(_bgs)) for i in range(3))
im=Image.new('RGB',(W,H),BG); d=ImageDraw.Draw(im)
def font(n,z): return ImageFont.truetype(F+n,z)
def tracked(t,f,y,tr,fill,cx=W/2):
    ws=[d.textlength(c,font=f) for c in t]; x=cx-(sum(ws)+tr*(len(t)-1))/2
    for c,w in zip(t,ws): d.text((x,y),c,font=f,fill=fill); x+=w+tr
def centre(t,f,y,fill,cx=W/2): d.text((cx-d.textlength(t,font=f)/2,y),t,font=f,fill=fill)
import numpy as np
def norm(p,tgt=np.array(s.get('bg_target',[240,240,242]),float)):
    a=np.asarray(p).astype(float); row=a[:,1:5,:].mean(axis=1)[:,None,:]; lum=a.mean(axis=2)[...,None]; rl=row.mean(axis=2)[...,None]
    m=np.clip((lum-110)/np.maximum(rl-110,1),0,1); return Image.fromarray(np.clip(a+m*(tgt-row),0,255).astype('uint8'))
tiles=[]; labels=[]
for it in s['items']:
    p=Image.open(SRC+it['code']+'.jpg').convert('RGB'); p=norm(p) if s.get('normalize') else p; w=it['w']; h=round(p.height*w/p.width); p=p.resize((w,h),Image.LANCZOS)
    x,y=it['x'],it['y']; bgc=p.getpixel((2,2)); m=Image.new('L',(W,H),0)
    pd=it.get('pad',s.get('pad',70)); ImageDraw.Draw(m).rectangle((x-pd,y-pd,x+w+pd,y+h+pd),fill=255); m=m.filter(ImageFilter.GaussianBlur(it.get('blur',s.get('blur',40))))
    im.paste(Image.new('RGB',(W,H),bgc),(0,0),m); tiles.append((p,x,y)); labels.append((it['label'],it['brand'],x+w/2,y+h))
for p,x,y in tiles: im.paste(p,(x,y))
d=ImageDraw.Draw(im)
tracked('SOIE ET OR',font('tenor-sans-latin-400-normal.woff',22),52,8,(60,60,64))
tracked(s.get('kicker',"NEW YEAR'S EVE").upper(),font('jost-latin-500-normal.woff',34),108,9,(150,122,70))
centre(s['title'],font('bodoni-moda-latin-400-normal.woff',66),160,(30,30,34))
centre(s['italic'],font('bodoni-moda-latin-400-italic.woff',56),238,(30,30,34))
lab=font('jost-latin-500-normal.woff',15); br=font('bodoni-moda-latin-400-italic.woff',19)
for t,b,cx,yb in labels:
    tracked(t.upper(),lab,yb+4,3,(120,112,100),cx)
    if s.get('show_brand',True): centre(b,br,yb+26,(150,140,128),cx)
ty=s.get('tagline_y',1160)
for i,t in enumerate(s['tagline']): centre(t,font('bodoni-moda-latin-400-italic.woff',30),ty+i*40,(60,60,66))
tracked(s.get('cta','SEE OUR LOOK · SOIE-ET-OR.COM'),font('jost-latin-500-normal.woff',22),1310,5,(50,50,54))
d.line((400,1365,600,1365),fill=(200,190,170),width=1)
tracked(s.get('footer',"NEW YEAR'S EVE OUTFITS").upper(),font('jost-latin-500-normal.woff',15),1384,4,(150,140,128))
im.save(s['out']); im.resize((500,750)).save('/tmp/'+s['out'].rsplit('/',1)[-1].replace('.png','.jpg'))
