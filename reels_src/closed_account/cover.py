#!/usr/bin/env python3
"""Reel cover (1080x1920). Text and logo stay inside the 3:4 profile-grid crop (y 240..1680).
Usage: python3 cover.py SRC_DIR OUT.jpg   (SRC_DIR holds work.mp4, optional logo.png)"""
import os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

SRC, OUT = sys.argv[1], sys.argv[2]
W, H = 1080, 1920
INK, ACCENT = (38, 34, 56), (102, 80, 180)
GRAD = [(79, 159, 184), (123, 108, 200), (192, 106, 174)]
FD = "/usr/share/fonts/opentype/inter/"
def font(n, s): return ImageFont.truetype(FD + n, s)

def grad(w, h):
    x = np.linspace(0, 1, w)[None, :, None]
    c0, c1, c2 = (np.array(c, float)[None, None, :] for c in GRAD)
    g = np.where(x < .5, c0 + (c1 - c0) * (x / .5), c1 + (c2 - c1) * ((x - .5) / .5))
    return Image.fromarray(np.repeat(g, h, 0).astype(np.uint8)).convert("RGBA")

def text(c, cx, y, s, f, col, track=0):
    tw = f.getlength(s) + track * (len(s) - 1)
    m = Image.new("L", (int(tw) + 20, int(f.size * 1.3)), 0); d = ImageDraw.Draw(m); x = 10
    for ch in s:
        d.text((x, 0), ch, font=f, fill=255); x += f.getlength(ch) + track
    fill = grad(*m.size) if col == "grad" else Image.new("RGBA", m.size, col + (255,))
    fill.putalpha(m); c.alpha_composite(fill, (int(cx - m.width / 2), int(y)))

# --- photo: calm moment at the laptop
raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", "16.0", "-i", os.path.join(SRC, "work.mp4"), "-frames:v", "1",
                      "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE, check=True).stdout
fr = Image.fromarray(np.frombuffer(raw, np.uint8).reshape(1920, 1080, 3))
z, fx, fy = 1.4, 470, 930
ww, wh = W / z, H / z
x0 = min(max(fx - ww / 2, 0), 1080 - ww); y0 = min(max(fy - wh / 2, 0), 1920 - wh)
c = fr.resize((W, H), Image.LANCZOS, box=(x0, y0, x0 + ww, y0 + wh)).convert("RGBA")
# gentle warm/bright grade
a = np.array(c).astype(np.float32); a[..., :3] = a[..., :3] * 1.04 + 6; a[..., 0] += 4; a[..., 2] -= 2
c = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))

# --- light fades (top for logo, bottom for headline) in brand off-white
y = np.arange(H)[:, None].astype(np.float32)
alpha = np.maximum(np.clip((y - 980) / 300, 0, 1) ** 1.3, np.clip((470 - y) / 300, 0, 1) ** 1.5 * .85)
fade = Image.new("RGBA", (W, H), (251, 249, 254, 0))
fade.putalpha(Image.fromarray((np.repeat(alpha, W, 1) * 255).astype(np.uint8)))
c.alpha_composite(fade)
# soft brand glows in the bottom corners
yy, xx = np.mgrid[0:H, 0:W]
for (gx, gy, col) in ((0, H, GRAD[0]), (W, H, GRAD[2])):
    m = np.exp(-(((xx - gx) ** 2 + (yy - gy) ** 2) / (2 * 520 ** 2))) * 0.30 * np.clip((yy - 1150) / 300, 0, 1)
    g = Image.new("RGBA", (W, H), col + (0,)); g.putalpha(Image.fromarray((m * 255).astype(np.uint8)))
    c.alpha_composite(g)

d = ImageDraw.Draw(c)
# --- logo (top, inside grid crop)
lp = os.path.join(SRC, "logo.png")
if os.path.exists(lp):
    lg = Image.open(lp).convert("RGBA"); lg = lg.resize((520, int(lg.height * 520 / lg.width)), Image.LANCZOS)
    c.alpha_composite(lg, (int(W / 2 - lg.width / 2), 285))
else:
    text(c, W / 2, 285, "Moldir Bolebay", font("InterDisplay-SemiBoldItalic.otf", 68), "grad")
    text(c, W / 2, 372, "САЛЫҚ БОЙЫНША КЕҢЕСШІ", font("Inter-Bold.otf", 23), ACCENT, 5)

# --- headline block
pill_f = font("Inter-SemiBold.otf", 32); s = "КЛИЕНТ КЕЙСІ"; pw = pill_f.getlength(s) + 60
d.rounded_rectangle((W / 2 - pw / 2, 1040, W / 2 + pw / 2, 1104), 32, fill=(255, 255, 255, 235), outline=ACCENT + (120,), width=2)
d.text((W / 2, 1072), s, font=pill_f, fill=ACCENT + (255,), anchor="mm")
text(c, W / 2, 1150, "9 АЙ", font("InterDisplay-ExtraBold.otf", 250), "grad")
text(c, W / 2, 1440, "жабық тұрған шот", font("InterDisplay-Bold.otf", 76), INK)
text(c, W / 2, 1535, "қалай ашылды?", font("InterDisplay-ExtraBold.otf", 76), "grad")

c.convert("RGB").save(OUT, quality=95)
# grid preview (3:4 centre crop) next to the full cover, for checking
prev = Image.new("RGB", (W + 40 + W, H), (255, 255, 255)); prev.paste(c.convert("RGB"), (0, 0))
prev.paste(c.convert("RGB").crop((0, 240, W, 1680)), (W + 40, 240)); prev.save(OUT.replace(".jpg", "_preview.jpg"), quality=80)
