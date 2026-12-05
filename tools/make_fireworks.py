"""Dusk grade of a Pexels photo + animated fireworks, rendered as a looping video and a still.
usage: fireworks.py src out_prefix crop(x0,y0,x1,y1) width secs"""
import sys, numpy as np, subprocess, tempfile, os, math
from PIL import Image, ImageFilter
src, out, crop, W, secs = sys.argv[1], sys.argv[2], [int(v) for v in sys.argv[3].split(',')], int(sys.argv[4]), float(sys.argv[5])
SKY = float(sys.argv[6]) if len(sys.argv) > 6 else 0.78   # fraction of the height where the skyline starts
CRF = sys.argv[7] if len(sys.argv) > 7 else '28'          # 18 for pins, 28 for the site
FPS = 24
im = Image.open(src).convert('RGB').crop(crop)
H = round(im.height * W / im.width) // 2 * 2; im = im.resize((W, H), Image.LANCZOS)
a = np.asarray(im).astype(np.float32) / 255
# dusk: darken more at the top (sky), cool the sky toward deep navy, keep the warm tower
y = np.linspace(0, 1, H)[:, None, None]
L = (0.299*a[..., 0] + 0.587*a[..., 1] + 0.114*a[..., 2])[..., None]
warm = np.clip((a[..., 0:1] - a[..., 2:3]) * 3, 0, 1)            # tower / stone
sky = 1 - warm
night = np.array([0.10, 0.12, 0.22])
dark = 0.22 + 0.40 * y                                          # top darker
a = a * dark * (1 - 0.35*sky) + night * sky * (1 - y) * 0.45
a = a * (1 + 0.25*warm)                                          # tower keeps its glow
a = L*0.12 + a*0.88
base = np.clip(a, 0, 1)
_b = Image.fromarray((base*255).astype(np.uint8))      # sharpen: a little everywhere, more on the tower's ironwork
_s1 = np.asarray(_b.filter(ImageFilter.UnsharpMask(radius=1.2, percent=70, threshold=2))).astype(np.float32)/255
_s2 = np.asarray(_b.filter(ImageFilter.UnsharpMask(radius=2.2, percent=170, threshold=1))).astype(np.float32)/255
_tm = np.clip(warm * 1.5, 0, 1) * (y < SKY + 0.15)
base = _s1 * (1 - _tm) + _s2 * _tm
behind = np.asarray(Image.fromarray((np.clip(1 - warm[..., 0]*1.6, 0, 1)*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.5))).astype(np.float32)[..., None]/255
behind = behind * np.clip((SKY - y) * 6, 0, 1)            # nothing below the skyline
rng = np.random.default_rng(7)
N = int(secs * FPS)
# bursts: (t0, x, y, colour, size, n)
cols = [(1.0, .86, .55), (1.0, .35, .45), (.45, .7, 1.0), (1.0, .95, .9), (.75, .45, 1.0), (.5, 1.0, .65), (1.0, .55, .25)]
bursts = []
for k in range(11):
    t0 = (k * secs / 11 + rng.uniform(-.15, .15)) % secs
    side = rng.choice([-1, 1])
    x = W * ((k * 0.37 + rng.uniform(-.06, .06)) % 0.9 + 0.05); yy = H * rng.uniform(0.06, SKY * 0.55)
    bursts.append((t0, x, yy, cols[k % len(cols)], rng.uniform(0.11, 0.17) * W, 230))
LIFE = 2.4
from PIL import ImageDraw
parts = []
for (t0, x, yy, c, R, n) in bursts:
    ang = rng.uniform(0, 2*np.pi, n); spd = R * rng.uniform(0.15, 1.0, n) ** 0.8
    parts.append((t0, x, yy, c, ang, spd, rng.uniform(0, 6.3, n)))
def pos(x, yy, ang, spd, tt):
    s2 = spd * (1 - np.exp(-3.0 * tt)); return x + np.cos(ang)*s2, yy + np.sin(ang)*s2 + 0.018*W*tt**2
tmp = tempfile.mkdtemp()
for f in range(N):
    t = f / FPS
    layer = Image.new('RGB', (W, H)); d = ImageDraw.Draw(layer)
    for (t0, x, yy, c, ang, spd, ph) in parts:
        for loop in (0, -secs, secs):
            dt = t - (t0 + loop)
            if not (0 <= dt < LIFE): continue
            fade = (1 - dt/LIFE) ** 1.4
            x1, y1 = pos(x, yy, ang, spd, dt); x0, y0 = pos(x, yy, ang, spd, max(dt - 0.09, 0))
            tw = 0.55 + 0.45*np.sin(f*1.9 + ph) if dt > LIFE*0.45 else np.ones_like(ph)
            for i in range(len(ang)):
                v = fade * tw[i]; col = tuple(int(255*min(1, ci*v)) for ci in c)
                d.line((x0[i], y0[i], x1[i], y1[i]), fill=col, width=3)
            if dt < 0.12:                                       # the flash
                r = W*0.005*(1-dt/0.12)+1; d.ellipse((x-r, yy-r, x+r, yy+r), fill=(255, 240, 210))
    px = np.asarray(layer).astype(np.float32)/255
    if px.any():
        px = px + np.asarray(layer.filter(ImageFilter.GaussianBlur(W/320))).astype(np.float32)/255*2.6 \
                + np.asarray(layer.filter(ImageFilter.GaussianBlur(W/80))).astype(np.float32)/255*1.9
    px = px * behind                                            # fireworks sit behind the tower and the people
    frame = 1 - (1 - base) * (1 - np.clip(px, 0, 1))
    img = Image.fromarray((np.clip(frame, 0, 1)*255).astype(np.uint8)); img.save(f'{tmp}/{f:04d}.png')
    if f == int(N*0.3): img.save(out + '.jpg', quality=88)
subprocess.run(['ffmpeg','-y','-loglevel','error','-framerate',str(FPS),'-i',f'{tmp}/%04d.png','-c:v','libx264','-pix_fmt','yuv420p','-crf',CRF,'-preset','slow','-movflags','+faststart','-an',out+'.mp4'],check=True)
subprocess.run(['ffmpeg','-y','-loglevel','error','-framerate',str(FPS),'-i',f'{tmp}/%04d.png','-c:v','libvpx-vp9','-b:v','0','-crf','38','-an',out+'.webm'],check=True)
print('wrote', out, os.path.getsize(out+'.mp4')//1024, 'kB mp4', os.path.getsize(out+'.webm')//1024, 'kB webm')
