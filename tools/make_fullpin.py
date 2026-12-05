#!/usr/bin/env python3
"""Full-bleed photo pin (1000x1500): the photo fills the pin, a soft dark fade at the foot carries a
short title. Video: 8 s slow zoom (Ken Burns). Our own or licensed photos only.
usage: make_fullpin.py spec.json   spec: [{"file","photo","focus_x","focus_y","kicker","title","italic","cta","bw","snow"}]"""
import json, os, sys, subprocess, tempfile, shutil, random, math
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); F = os.path.join(HERE, 'fonts') + '/'
W, H, FPS, SECS = 1000, 1500, 24, 8
def overlay(s):
    o = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(o)
    for y in range(H - 640, H):
        d.line((0, y, W, y), fill=(10, 10, 14, int(s.get('fade', 220) * ((y - (H - 640)) / 640) ** 1.6)))
    for y in range(0, 180):
        d.line((0, y, W, y), fill=(10, 10, 14, int(90 * (1 - y / 180))))
    def tracked(t, f, y, tr, fill):
        ws = [d.textlength(ch, font=f) for ch in t]; x = (W - sum(ws) - tr * (len(t) - 1)) / 2
        for ch, w in zip(t, ws): d.text((x, y), ch, font=f, fill=fill); x += w + tr
    def fit(t, name, size):
        f = ImageFont.truetype(F + name, size)
        while d.textlength(t, font=f) > W - 120: size -= 2; f = ImageFont.truetype(F + name, size)
        return f
    tracked('SOIE ET OR', ImageFont.truetype(F + 'tenor-sans-latin-400-normal.woff', 26), 70, 9, (255, 255, 255, 235))
    ks = s.get('kicker_size', 24); tracked(s['kicker'].upper(), ImageFont.truetype(F + 'jost-latin-500-normal.woff', ks), H - 330 - (ks - 24), 6, tuple(s.get('kicker_fill', (226, 200, 140, 255))))
    for t, name, y in ((s['title'], 'bodoni-moda-latin-400-normal.woff', H - 282), (s['italic'], 'bodoni-moda-latin-400-italic.woff', H - 200)):
        f = fit(t, name, 66); d.text(((W - d.textlength(t, font=f)) / 2, y), t, font=f, fill=(255, 255, 255, 255))
    tracked(s.get('cta', 'SEE THE STORY · SOIE-ET-OR.COM'), ImageFont.truetype(F + 'jost-latin-500-normal.woff', 20), H - 92, 5, (255, 255, 255, 220))
    return o
def flakes(n=260, seed=7):
    r = random.Random(seed); out = []
    for _ in range(n):
        z = r.random() ** 1.7                       # depth: most flakes small and far away
        out.append(dict(x=r.uniform(0, W), y=r.uniform(0, H), rad=1.2 + 5.5 * z, sp=40 + 170 * z,
                        sway=r.uniform(6, 26), ph=r.uniform(0, 6.3), a=int(130 + 110 * z)))
    return out
def snow(fr, fl, t):
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for f in fl:
        y = (f['y'] + f['sp'] * t) % (H + 20) - 10
        x = (f['x'] + f['sway'] * math.sin(t * 1.3 + f['ph']) + 12 * t) % W
        r = f['rad']; d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, f['a']))
    return Image.alpha_composite(fr, lay.filter(ImageFilter.GaussianBlur(1.1)))
def base(s):
    im = Image.open(os.path.join(ROOT, s['photo'])).convert('RGB')
    if s.get('bw'): im = ImageOps.autocontrast(im.convert('L'), cutoff=1).convert('RGB')
    w, h = im.size; fx, fy = s.get('focus_x', .5), s.get('focus_y', .5)
    if w / h > W / H: nw = int(h * W / H); x = int((w - nw) * fx); im = im.crop((x, 0, x + nw, h))
    else: nh = int(w * H / W); y = int((h - nh) * fy); im = im.crop((0, y, w, y + nh))
    im = im.resize((int(W * 1.08), int(H * 1.08)), Image.LANCZOS)
    return im.filter(ImageFilter.UnsharpMask(1.2, 50, 2))
for s in json.load(open(sys.argv[1])):
    out = os.path.join(os.path.dirname(os.path.abspath(sys.argv[1])), s['file']); b = base(s); ov = overlay(s); fl = flakes() if s.get('snow') else None; tmp = tempfile.mkdtemp()
    for f in range(FPS * SECS):
        z = 1.08 - 0.07 * (f / (FPS * SECS - 1))          # slow zoom out
        cw, ch = W * z / 1.08 * 1.0, H * z / 1.08
        cx, cy = b.width / 2, b.height / 2
        fr = b.crop((cx - cw / 2 * 1.08, cy - ch / 2 * 1.08, cx + cw / 2 * 1.08, cy + ch / 2 * 1.08)).resize((W, H), Image.BILINEAR)
        fr = fr.convert('RGBA')
        if fl: fr = snow(fr, fl, f / FPS)
        fr = Image.alpha_composite(fr, ov).convert('RGB'); fr.save(f'{tmp}/{f:04d}.jpg', quality=92)
        if f == 0: fr.save(out + '.png')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', f'{tmp}/%04d.jpg', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '21', '-movflags', '+faststart', '-an', out + '.mp4'], check=True)
    shutil.rmtree(tmp, ignore_errors=True); print('made', s['file'])
