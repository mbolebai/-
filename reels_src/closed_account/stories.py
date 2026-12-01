#!/usr/bin/env python3
"""Two warm-up Instagram stories (image + video slate) for the closed-account reel (1080x1920, light brand theme).
Usage: python3 stories.py SRC_DIR OUT_DIR
SRC_DIR: work.mp4, vid2.mp4, shot_wa1.jpg (optional logo.png). Interactive stickers (poll, quiz,
slider, countdown) are added in the Instagram app in the empty zones marked in the README."""
import os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SRC, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
W, H = 1080, 1920
INK, ACCENT, MUTED = (38, 34, 56), (102, 80, 180), (110, 104, 130)
GRAD = [(79, 159, 184), (123, 108, 200), (192, 106, 174)]
FD = "/usr/share/fonts/opentype/inter/"
def font(n, s): return ImageFont.truetype(FD + n, s)
F_HUGE = font("InterDisplay-ExtraBold.otf", 230)
F_BIG = font("InterDisplay-ExtraBold.otf", 92)
F_H1 = font("InterDisplay-Bold.otf", 70)
F_H2 = font("Inter-SemiBold.otf", 50)
F_SM = font("Inter-Medium.otf", 40)
F_PILL = font("Inter-SemiBold.otf", 32)
F_CHIP = font("Inter-SemiBold.otf", 40)

def grad(w, h):
    x = np.linspace(0, 1, w)[None, :, None]
    c0, c1, c2 = (np.array(c, float)[None, None, :] for c in GRAD)
    g = np.where(x < .5, c0 + (c1 - c0) * (x / .5), c1 + (c2 - c1) * ((x - .5) / .5))
    return Image.fromarray(np.repeat(g, h, 0).astype(np.uint8)).convert("RGBA")

def bg():
    y = np.linspace(0, 1, H)[:, None, None]
    top, bot = np.array([253, 251, 255], float), np.array([245, 241, 250], float)
    img = np.repeat(top + (bot - top) * y, W, 1)
    yy, xx = np.mgrid[0:H, 0:W]
    for cx, cy, r, col, s in ((0, 0, 560, GRAD[0], .35), (W, H, 640, GRAD[2], .35)):
        d = np.exp(-(((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * r * r)))[..., None]
        img = img + d * s * (np.array(col, float) - img)
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).convert("RGBA")

def text(c, cx, y, s, f, col, track=0, anchor="c"):
    tw = f.getlength(s) + track * (len(s) - 1)
    m = Image.new("L", (int(tw) + 20, int(f.size * 1.3)), 0); d = ImageDraw.Draw(m); x = 10
    for ch in s:
        d.text((x, 0), ch, font=f, fill=255); x += f.getlength(ch) + track
    fill = grad(*m.size) if col == "grad" else Image.new("RGBA", m.size, col + (255,))
    fill.putalpha(m)
    c.alpha_composite(fill, (int(cx - m.width / 2) if anchor == "c" else int(cx), int(y)))
    return y + f.size * 1.25

def lines(c, y, rows, gap=0):
    for s, f, col in rows:
        y = text(c, W / 2, y, s, f, col) + gap
    return y

def logo(c):
    lp = os.path.join(SRC, "logo.png")
    if os.path.exists(lp):
        lg = Image.open(lp).convert("RGBA"); lg = lg.resize((500, int(lg.height * 500 / lg.width)), Image.LANCZOS)
        c.alpha_composite(lg, (int(W / 2 - 250), 110)); return
    text(c, W / 2, 112, "Moldir Bolebay", font("InterDisplay-SemiBoldItalic.otf", 66), "grad")
    text(c, W / 2, 196, "САЛЫҚ БОЙЫНША КЕҢЕСШІ", font("Inter-Bold.otf", 22), ACCENT, 5)

def pill(c, cy, s, col=ACCENT):
    d = ImageDraw.Draw(c); pw = F_PILL.getlength(s) + 60
    d.rounded_rectangle((W / 2 - pw / 2, cy - 32, W / 2 + pw / 2, cy + 32), 32, fill=(255, 255, 255, 235),
                        outline=col + (130,), width=2)
    d.text((W / 2, cy), s, font=F_PILL, fill=col + (255,), anchor="mm")

def card(c, im, cx, cy, w, r=36):
    im = im.convert("RGBA").resize((w, int(im.height * w / im.width)), Image.LANCZOS)
    m = Image.new("L", im.size, 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, im.width - 1, im.height - 1), r, fill=255)
    pad = 70; sh = Image.new("L", (im.width + 2 * pad, im.height + 2 * pad), 0)
    ImageDraw.Draw(sh).rounded_rectangle((pad, pad + 16, pad + im.width, pad + im.height + 16), r, fill=70)
    sh = sh.filter(ImageFilter.GaussianBlur(26)); s = Image.new("RGBA", sh.size, (60, 40, 110, 0)); s.putalpha(sh)
    c.alpha_composite(s, (int(cx - s.width / 2), int(cy - s.height / 2)))
    im.putalpha(m); c.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))
    return cy + im.height / 2

def frame(path, t):
    w, h = (int(x) for x in subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
            "stream=width,height", "-of", "csv=p=0", path]).decode().split(","))
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", path, "-frames:v", "1", "-f", "rawvideo",
                          "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE, check=True).stdout
    return Image.fromarray(np.frombuffer(raw, np.uint8).reshape(h, w, 3))

def sticker_zone(c, cy, h=300):
    """faint guide only in the *_guide preview; final story keeps the zone clean."""
    g = c.copy(); d = ImageDraw.Draw(g)
    d.rounded_rectangle((140, cy - h / 2, W - 140, cy + h / 2), 40, outline=GRAD[2] + (200,), width=4)
    d.text((W / 2, cy), "стикер осында", font=F_SM, fill=GRAD[2] + (255,), anchor="mm")
    return g

def save(c, name, zone=None):
    c.convert("RGB").save(os.path.join(OUT, name + ".jpg"), quality=95)
    if zone: sticker_zone(c, *zone).convert("RGB").save(os.path.join(OUT, name + "_guide.jpg"), quality=80)

# Story 1 — hook + teaser + poll (single image)
c = bg(); logo(c)
pill(c, 400, "КЛИЕНТ КЕЙСІ")
text(c, W / 2, 430, "9 АЙ", F_HUGE, "grad")
lines(c, 705, [("клиенттің банк шоты", F_H1, INK), ("жабық тұрды", F_H1, INK)])
y = card(c, Image.open(os.path.join(SRC, "shot_wa1.jpg")), W / 2, 1075, 900)
text(c, W / 2, y + 45, "Сізде де болды ма?", F_BIG, "grad")
save(c, "story1_poll", (1500, 200))

# Story 2 (video) end slate
c = bg(); logo(c)
lines(c, 700, [("Шот қалай ашылды?", F_BIG, INK), ("Жалғасы — Reels-те", F_H1, "grad")], gap=10)
c.convert("RGB").save(os.path.join(OUT, "_slate.png"))
print("ok")
