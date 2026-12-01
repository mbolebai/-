#!/usr/bin/env python3
"""Render the "9 months closed account" Instagram Reel (1080x1920, 30 fps).

Usage:  python3 render.py SRC_DIR OUT_MP4
SRC_DIR must contain: vid1.mp4 vid2.mp4 shot_wa1.jpg shot2.jpg shot_wa2.jpg voice.m4a
Optional: logo.png (replaces the typographic wordmark), accountant.mp4 (used in
the "work" scenes I-L instead of the animated graphic cards).
"""
import math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SRC, OUT = sys.argv[1], sys.argv[2]
W, H, FPS = 1080, 1920, 30
TEMPO = 1.06
# voiceover pauses trimmed (original seconds): [34.20, 34.75] and [40.55, 41.00]
CUTS = [(34.20, 34.75), (40.55, 41.00)]

def vmap(t):
    """original voiceover time -> reel time"""
    c = 0.0
    for a, b in CUTS:
        if t >= b: c += b - a
        elif t > a: c += t - a
    return (t - c) / TEMPO

FONT = "/usr/share/fonts/opentype/inter/"
def font(name, size): return ImageFont.truetype(FONT + name, size)

INK = (38, 34, 56)
ACCENT = (102, 80, 180)
MUTED = (110, 104, 130)
GRAD = [(79, 159, 184), (123, 108, 200), (192, 106, 174)]

def ease(x): x = min(max(x, 0.0), 1.0); return x * x * (3 - 2 * x)
def ease_out(x): x = min(max(x, 0.0), 1.0); return 1 - (1 - x) ** 3

def grad_img(w, h):
    x = np.linspace(0, 1, w)[None, :, None]
    c0, c1, c2 = (np.array(c, float)[None, None, :] for c in GRAD)
    g = np.where(x < .5, c0 + (c1 - c0) * (x / .5), c1 + (c2 - c1) * ((x - .5) / .5))
    return Image.fromarray(np.repeat(g, h, 0).astype(np.uint8))

# ---------------------------------------------------------------- text
def text_layer(lines, width=W, align="center", gap=14):
    """lines: list of (text, font, color|'grad', tracking). Returns RGBA."""
    sizes = []
    for txt, f, col, tr in lines:
        bb = f.getbbox(txt)
        w = bb[2] - bb[0] + tr * max(len(txt) - 1, 0)
        sizes.append((w, f.size * 1.22))
    h = int(sum(s[1] for s in sizes) + gap * (len(lines) - 1)) + 20
    layer = Image.new("RGBA", (width, h), (0, 0, 0, 0))
    y = 0
    for (txt, f, col, tr), (tw, lh) in zip(lines, sizes):
        x = (width - tw) / 2 if align == "center" else 70
        mask = Image.new("L", (width, int(lh) + 20), 0)
        d = ImageDraw.Draw(mask)
        if tr:
            cx = x
            for ch in txt:
                d.text((cx, 0), ch, font=f, fill=255)
                cx += f.getlength(ch) + tr
        else:
            d.text((x, 0), txt, font=f, fill=255)
        if col == "grad":
            fill = grad_img(width, mask.height).convert("RGBA")
        else:
            fill = Image.new("RGBA", mask.size, col + (255,))
        fill.putalpha(mask)
        layer.alpha_composite(fill, (0, int(y)))
        y += lh + gap
    return layer

def paste_anim(canvas, layer, cx, cy, t, delay=0.0, dur=0.45, rise=36):
    """fade + rise-in animation of an RGBA layer centred at (cx, cy)."""
    p = ease_out((t - delay) / dur)
    if p <= 0: return
    a = np.array(layer)
    a[..., 3] = (a[..., 3] * p).astype(np.uint8)
    lay = Image.fromarray(a)
    canvas.alpha_composite(lay, (int(cx - lay.width / 2), int(cy - lay.height / 2 + rise * (1 - p))))

# ---------------------------------------------------------------- background
def make_bg(warm):
    """light brand background; warm in [0,1]: 0 = cooler/greyer (frustration), 1 = warm glow."""
    y = np.linspace(0, 1, H)[:, None, None]
    top = np.array([253, 251, 255], float); bot = np.array([245, 241, 250], float)
    if warm < .5:
        bot = np.array([238, 238, 244], float); top = np.array([249, 249, 252], float)
    img = top + (bot - top) * y
    img = np.repeat(img, W, 1)
    yy, xx = np.mgrid[0:H, 0:W]
    def glow(cx, cy, r, col, s):
        d = np.exp(-(((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * r * r)))[..., None]
        return d * s * (np.array(col, float) - img)
    s = .18 + .22 * warm
    img = img + glow(0, 0, 520, GRAD[0], s) + glow(W, H, 620, GRAD[2], s)
    if warm > .5:
        img = img + glow(W, 260, 420, (255, 214, 170), .18 * warm)
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).convert("RGBA")

BG = {k: make_bg(k) for k in (0.0, 0.5, 1.0)}

# ---------------------------------------------------------------- logo
def make_logo(scale=1.0):
    p = os.path.join(SRC, "logo.png")
    if os.path.exists(p):
        im = Image.open(p).convert("RGBA")
        w = int(500 * scale); return im.resize((w, int(im.height * w / im.width)), Image.LANCZOS)
    f1 = font("InterDisplay-SemiBoldItalic.otf", int(66 * scale))
    f2 = font("Inter-Bold.otf", int(24 * scale))
    return text_layer([("Moldir Bolebay", f1, "grad", 0),
                       ("САЛЫҚ БОЙЫНША КЕҢЕСШІ", f2, ACCENT, int(5 * scale))], width=int(640 * scale), gap=0)

LOGO = make_logo(0.95)
LOGO_BIG = make_logo(1.35)

# ---------------------------------------------------------------- card helpers
def rounded_mask(w, h, r):
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), r, fill=255)
    return m

_shadow_cache = {}
def shadow(w, h, r):
    k = (w, h, r)
    if k not in _shadow_cache:
        pad = 70
        m = Image.new("L", (w + 2 * pad, h + 2 * pad), 0)
        ImageDraw.Draw(m).rounded_rectangle((pad, pad + 16, pad + w, pad + h + 16), r, fill=70)
        m = m.filter(ImageFilter.GaussianBlur(26))
        s = Image.new("RGBA", m.size, (60, 40, 110, 0)); s.putalpha(m)
        _shadow_cache[k] = s
    return _shadow_cache[k]

def place_card(canvas, img, cx, cy, r=38, scale=1.0, dim=0.0, sat=1.0):
    if scale != 1.0:
        img = img.resize((int(img.width * scale), int(img.height * scale)), Image.BICUBIC)
    if sat != 1.0:
        g = img.convert("L").convert("RGB")
        img = Image.blend(g, img.convert("RGB"), sat)
    img = img.convert("RGBA")
    if dim:
        img = Image.blend(img, Image.new("RGBA", img.size, (235, 233, 242, 255)), dim)
    img.putalpha(rounded_mask(img.width, img.height, int(r * scale)))
    sh = shadow(img.width, img.height, int(r * scale))
    canvas.alpha_composite(sh, (int(cx - sh.width / 2), int(cy - sh.height / 2)))
    canvas.alpha_composite(img, (int(cx - img.width / 2), int(cy - img.height / 2)))

def window(src, cw, ch, z, fx, fy):
    """crop src (PIL) to a card of cw x ch at zoom z around focus (fx, fy) in src px."""
    base = cw / src.width
    ww, wh = cw / (base * z), ch / (base * z)
    x0 = min(max(fx - ww / 2, 0), src.width - ww); y0 = min(max(fy - wh / 2, 0), src.height - wh)
    return src.resize((cw, ch), Image.BICUBIC, box=(x0, y0, x0 + ww, y0 + wh))

def load_clip(path, start, dur, rate=1.0, blur_box=None):
    n = int(round(dur * FPS)) + 2
    vf = f"setpts=PTS/{rate},fps={FPS}"
    cmd = ["ffmpeg", "-v", "error", "-ss", str(start), "-i", path, "-vf", vf,
           "-frames:v", str(n), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    probe = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                     "stream=width,height", "-of", "csv=p=0", path]).decode().split(",")
    w, h = int(probe[0]), int(probe[1])
    raw = subprocess.run(cmd, stdout=subprocess.PIPE, check=True).stdout
    frames = np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3)
    out = []
    for f in frames:
        im = Image.fromarray(f)
        if blur_box:
            reg = im.crop(blur_box).filter(ImageFilter.GaussianBlur(9)); im.paste(reg, blur_box[:2])
        out.append(im)
    return out

# ---------------------------------------------------------------- fonts
F_HUGE = font("InterDisplay-ExtraBold.otf", 300)
F_BIG = font("InterDisplay-ExtraBold.otf", 124)
F_BIG2 = font("InterDisplay-ExtraBold.otf", 88)
F_H1 = font("InterDisplay-Bold.otf", 74)
F_H2 = font("Inter-SemiBold.otf", 52)
F_SM = font("Inter-Medium.otf", 38)
F_TAG = font("Inter-SemiBold.otf", 30)
F_CHK = font("InterDisplay-Bold.otf", 58)
F_CHIP = font("Inter-SemiBold.otf", 37)

def caption(lines):  # helper: list of (text, kind)
    m = {"h1": F_H1, "h2": F_H2, "big": F_BIG, "big2": F_BIG2, "sm": F_SM}
    return [text_layer([(t, m[k], c, 0)]) for t, k, c in lines]

def tag_pill(text, col=ACCENT):
    f = F_TAG; tw = f.getlength(text)
    im = Image.new("RGBA", (int(tw + 56), 62), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, im.width - 1, 61), 31, fill=col + (28,), outline=col + (90,), width=2)
    d.text((28, 12), text, font=f, fill=col + (255,))
    return im

def draw_check(canvas, cx, cy, r, p, col=GRAD[1]):
    if p <= 0: return
    lay = Image.new("RGBA", (2 * r + 8, 2 * r + 8), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.ellipse((4, 4, 2 * r + 4, 2 * r + 4), fill=col + (int(255 * min(1, p * 2)),))
    pts = [(r * .55 + 4, r * 1.05 + 4), (r * .88 + 4, r * 1.38 + 4), (r * 1.5 + 4, r * .7 + 4)]
    q = ease_out((p - .3) / .7)
    if q > 0:
        seg1 = min(q * 2, 1); seg2 = max(0, q * 2 - 1)
        a = pts[0]; b = (pts[0][0] + (pts[1][0] - pts[0][0]) * seg1, pts[0][1] + (pts[1][1] - pts[0][1]) * seg1)
        d.line([a, b], fill=(255, 255, 255, 255), width=max(4, r // 5))
        if seg2 > 0:
            c = (pts[1][0] + (pts[2][0] - pts[1][0]) * seg2, pts[1][1] + (pts[2][1] - pts[1][1]) * seg2)
            d.line([pts[1], c], fill=(255, 255, 255, 255), width=max(4, r // 5), joint="curve")
    s = .6 + .4 * ease_out(p)
    lay = lay.resize((int(lay.width * s), int(lay.height * s)), Image.BICUBIC)
    canvas.alpha_composite(lay, (int(cx - lay.width / 2), int(cy - lay.height / 2)))

# ---------------------------------------------------------------- sources
def img(name): return Image.open(os.path.join(SRC, name)).convert("RGB")
SHOT_MAR, SHOT_OPEN, SHOT_THANKS = img("shot_wa1.jpg"), img("shot2.jpg"), img("shot_wa2.jpg")
V1, V2 = os.path.join(SRC, "vid1.mp4"), os.path.join(SRC, "vid2.mp4")
V2_BLUR = (402, 192, 494, 284)  # client's profile photo in the voice-note bubble
ACC = os.path.join(SRC, "accountant.mp4")
HAS_ACC = os.path.exists(ACC)

CARD_W, CARD_H, CARD_CY = 940, 1000, 820
CAP_Y = 1470

# ================================================================ scenes
class Scene:
    warm = 0.5
    def __init__(self, t0, t1): self.t0, self.t1 = t0, t1; self.cache = None
    @property
    def dur(self): return self.t1 - self.t0
    def prepare(self): pass
    def release(self): self.cache = None
    def bg(self): return BG[self.warm].copy()
    def draw(self, c, t): pass
    def frame(self, t):
        c = self.bg(); self.draw(c, t); return c

def clip_frame(frames, t, rate_scale=1.0):
    i = min(int(t * FPS * rate_scale), len(frames) - 1); return frames[max(i, 0)]

class Hook(Scene):
    warm = 0.0
    def prepare(self):
        self.cache = dict(num=text_layer([("9 АЙ", F_HUGE, "grad", 0)]),
                          l1=text_layer([("банк шоты", F_H1, INK, 0)]),
                          l2=text_layer([("жабық тұрды", F_H1, INK, 0)]),
                          tag=tag_pill("КЛИЕНТ КЕЙСІ"))
    def draw(self, c, t):
        k = self.cache
        s = 1.0 + .05 * t / self.dur
        num = k["num"]; p = ease_out(t / .6)
        n2 = num.resize((int(num.width * s * (.85 + .15 * p)), int(num.height * s * (.85 + .15 * p))), Image.BICUBIC)
        a = np.array(n2); a[..., 3] = (a[..., 3] * p).astype(np.uint8)
        n2 = Image.fromarray(a)
        c.alpha_composite(n2, (int(W / 2 - n2.width / 2), int(820 - n2.height / 2)))
        paste_anim(c, k["tag"], W / 2, 560, t, .1)
        paste_anim(c, k["l1"], W / 2, 1080, t, .45)
        paste_anim(c, k["l2"], W / 2, 1180, t, .65)
        # lock icon
        p2 = ease_out((t - 1.0) / .5)
        if p2 > 0:
            d = ImageDraw.Draw(c); cx, cy = W / 2, 1390; a = int(255 * p2)
            d.rounded_rectangle((cx - 52, cy - 10, cx + 52, cy + 70), 14, fill=ACCENT + (a,))
            d.arc((cx - 36, cy - 66, cx + 36, cy + 10), 180, 360, fill=ACCENT + (a,), width=14)
            d.ellipse((cx - 9, cy + 18, cx + 9, cy + 36), fill=(255, 255, 255, a))

class VideoCard(Scene):
    def __init__(self, t0, t1, path, start, rate, z0, z1, f0, f1, caps, warm=0.5, sat=1.0, blur=None, card_h=CARD_H):
        super().__init__(t0, t1); self.path, self.start, self.rate = path, start, rate
        self.z0, self.z1, self.f0, self.f1, self.caps, self.warm, self.sat, self.blur = z0, z1, f0, f1, caps, warm, sat, blur
        self.card_h = card_h
    def prepare(self):
        self.cache = dict(frames=load_clip(self.path, self.start, self.dur + .6, self.rate, self.blur),
                          caps=[(caption(lines), d) for lines, d in self.caps])
    def draw(self, c, t):
        fr = clip_frame(self.cache["frames"], t + .2)
        e = ease(t / self.dur)
        z = self.z0 + (self.z1 - self.z0) * e
        fx = self.f0[0] + (self.f1[0] - self.f0[0]) * e; fy = self.f0[1] + (self.f1[1] - self.f0[1]) * e
        card = window(fr, CARD_W, self.card_h, z, fx, fy)
        place_card(c, card, W / 2, CARD_CY - (CARD_H - self.card_h) / 2, sat=self.sat)
        draw_caps(c, self.cache["caps"], t, CARD_CY + self.card_h / 2 - (CARD_H - self.card_h) / 2 + 40)

def draw_caps(c, caps, t, top):
    y = top
    for layers, delay in caps:
        for L in layers:
            paste_anim(c, L, W / 2, y + L.height / 2, t, delay)
            y += L.height + 2
        y += 10

class ShotCard(Scene):
    def __init__(self, t0, t1, im, caps, warm=0.5, cy=820, width=1000, z1=1.08, pre=None):
        super().__init__(t0, t1); self.im, self.caps, self.warm, self.cy, self.width, self.z1, self.pre = im, caps, warm, cy, width, z1, pre
    def prepare(self):
        im = self.im.resize((self.width, int(self.im.height * self.width / self.im.width)), Image.LANCZOS)
        self.cache = dict(im=im, caps=[(caption(l), d) for l, d in self.caps],
                          pre=[(caption(l), d) for l, d in (self.pre or [])])
    def draw(self, c, t):
        k = self.cache; e = ease(t / self.dur)
        s = 0.96 + (self.z1 - .96) * e
        p = ease_out(t / .5)
        place_card(c, k["im"], W / 2, self.cy + 30 * (1 - p) - 10 * e, r=34, scale=s)
        if k["pre"]:
            draw_caps(c, k["pre"], t, self.cy - k["im"].height / 2 - 300)
        draw_caps(c, k["caps"], t, self.cy + k["im"].height * s / 2 + 80)

class Route(Scene):
    """sent from office to office: 4 chips around a loop with a travelling dot."""
    warm = 0.0
    NODES = ["Салық басқармасы", "Медициналық\nсақтандыру", "ХҚКО (ЦОН)", "БЖЗҚ (ЕНПФ)"]
    def prepare(self):
        self.cache = dict(caps=[(caption([("Бірінен-біріне жіберді", "h1", INK)]), 1.2),
                                (caption([("Нақты жауап — жоқ", "h2", ACCENT)]), 2.4)])
    def draw(self, c, t):
        d = ImageDraw.Draw(c)
        cx, cy, rx, ry = W / 2, 800, 320, 360
        pos = [(cx, cy - ry), (cx + rx, cy), (cx, cy + ry), (cx - rx, cy)]
        # loop ellipse (dashed)
        for i in range(72):
            if i % 2: continue
            a0 = i / 72 * 2 * math.pi; a1 = (i + 1) / 72 * 2 * math.pi
            d.line([(cx + rx * math.cos(a0), cy + ry * math.sin(a0)), (cx + rx * math.cos(a1), cy + ry * math.sin(a1))],
                   fill=MUTED + (110,), width=5)
        # travelling dot (client)
        a = -math.pi / 2 + t * 2.2
        px, py = cx + rx * math.cos(a), cy + ry * math.sin(a)
        for rr, al in ((42, 50), (26, 255)):
            d.ellipse((px - rr, py - rr, px + rr, py + rr), fill=GRAD[2] + (al,))
        active = int(((a + math.pi / 2) % (2 * math.pi)) / (math.pi / 2) + .5) % 4
        for i, ((x, y), name) in enumerate(zip(pos, self.NODES)):
            p = ease_out((t - .15 * i) / .45)
            if p <= 0: continue
            lines = name.split("\n"); f = F_CHIP
            tw = max(f.getlength(l) for l in lines); th = 48 * len(lines)
            bw, bh = tw + 60, th + 44
            box = Image.new("RGBA", (int(bw), int(bh)), (0, 0, 0, 0)); bd = ImageDraw.Draw(box)
            hl = i == active
            bd.rounded_rectangle((0, 0, bw - 1, bh - 1), 26, fill=(255, 255, 255, 255),
                                 outline=(GRAD[2] if hl else (210, 205, 225)) + (255,), width=4 if hl else 2)
            for j, l in enumerate(lines):
                bd.text(((bw - f.getlength(l)) / 2, 18 + 48 * j), l, font=f, fill=INK + (255,))
            s = .8 + .2 * p
            box = box.resize((int(bw * s), int(bh * s)), Image.BICUBIC)
            al = np.array(box); al[..., 3] = (al[..., 3] * p).astype(np.uint8); box = Image.fromarray(al)
            sh = shadow(box.width, box.height, 26)
            c.alpha_composite(sh, (int(x - sh.width / 2), int(y - sh.height / 2)))
            c.alpha_composite(box, (int(x - box.width / 2), int(y - box.height / 2)))
        # question mark in the middle
        q = text_layer([("?", F_BIG, MUTED, 0)])
        paste_anim(c, q, cx, cy, t, .6)
        draw_caps(c, self.cache["caps"], t, 1340)

class Work(Scene):
    """turning-point / work scenes: accountant footage if given, else animated graphic card."""
    warm = 1.0
    def __init__(self, t0, t1, heads, checks=(), icon=None, acc_start=0.0):
        super().__init__(t0, t1); self.heads, self.checks, self.icon, self.acc_start = heads, checks, icon, acc_start
    def prepare(self):
        self.cache = dict(heads=[(caption(l), d) for l, d in self.heads],
                          checks=[(text_layer([(txt, F_CHK, INK, 0)], width=820, align="left"), d) for txt, d in self.checks])
        if HAS_ACC:
            self.cache["frames"] = load_clip(ACC, self.acc_start, self.dur + .6)
    def draw(self, c, t):
        k = self.cache
        if HAS_ACC:
            fr = clip_frame(k["frames"], t + .2)
            ch = 900
            card = window(fr, CARD_W, ch, 1.0 + .06 * t / self.dur, fr.width / 2, fr.height / 2)
            place_card(c, card, W / 2, 300 + ch / 2)
            top = 300 + ch + 50
        else:
            self.draw_icon(c, t)
            top = 980 if not self.checks else 560
        if self.checks and not HAS_ACC:
            draw_caps(c, k["heads"], t, 470)
            # soft panel behind the checklist
            pan = Image.new("RGBA", (900, 470), (0, 0, 0, 0))
            ImageDraw.Draw(pan).rounded_rectangle((0, 0, 899, 469), 40, fill=(255, 255, 255, 215))
            paste_anim(c, pan, W / 2, 1010, t, 0, .4, rise=20)
            y = 850
            for lay, dl in k["checks"]:
                draw_check(c, 210, y + 44, 50, (t - dl) / .5)
                paste_anim(c, lay, 300 + lay.width / 2, y + 38, t, dl + .1, rise=0)
                y += 210
        else:
            draw_caps(c, k["heads"], t, top)
            if self.checks:  # with footage: show checks as one line under heads
                y = top + 260
                for lay, dl in k["checks"]:
                    draw_check(c, 190, y + 34, 34, (t - dl) / .5)
                    paste_anim(c, lay, 260 + lay.width / 2, y + 30, t, dl + .1, rise=0)
                    y += 110
    def draw_icon(self, c, t):
        d = ImageDraw.Draw(c); p = ease_out(t / .6); cx, cy = W / 2, 690 - 20 * p
        a = int(255 * p)
        if self.icon == "doc":
            d.rounded_rectangle((cx - 150, cy - 190, cx + 150, cy + 190), 30, fill=(255, 255, 255, a), outline=ACCENT + (a,), width=6)
            for i, wl in enumerate((200, 230, 160, 210)):
                d.rounded_rectangle((cx - 110, cy - 120 + i * 62, cx - 110 + wl * min(1, max(0, (t - .3 - i * .15) / .4)), cy - 98 + i * 62), 11,
                                    fill=(GRAD[i % 3]) + (a,))
            # magnifier
            q = ease_out((t - 1.0) / .6); mx, my = cx + 120 + 30 * math.sin(t * 1.5), cy + 120
            if q > 0:
                qa = int(255 * q)
                d.ellipse((mx - 70, my - 70, mx + 70, my + 70), outline=GRAD[2] + (qa,), width=16)
                d.line((mx + 50, my + 50, mx + 120, my + 120), fill=GRAD[2] + (qa,), width=22)
        elif self.icon == "spark":
            for i in range(8):
                ang = i / 8 * 2 * math.pi + t * .4; r1, r2 = 140, 140 + 90 * p
                d.line((cx + r1 * math.cos(ang), cy + r1 * math.sin(ang), cx + r2 * math.cos(ang), cy + r2 * math.sin(ang)),
                       fill=GRAD[i % 3] + (a,), width=14)
            d.ellipse((cx - 95, cy - 95, cx + 95, cy + 95), fill=GRAD[1] + (a,))
            d.text((cx, cy + 4), "!", font=F_BIG, fill=(255, 255, 255, a), anchor="mm")

class Finale(ShotCard):
    """thanks screenshot + big logo end card."""
    def draw(self, c, t):
        if t < self.dur - 1.6:
            super().draw(c, t); return
        tt = t - (self.dur - 1.6)
        if tt < .35:  # fade old content out
            super().draw(c, t)
            veil = Image.new("RGBA", c.size, (253, 251, 255, int(255 * ease(tt / .35)))); c.alpha_composite(veil)
            return
        paste_anim(c, LOGO_BIG, W / 2, 860, tt - .35, 0, .6, rise=20)
        paste_anim(c, text_layer([("Салық сұрағыңыз бар ма?", F_H2, INK, 0), ("Жазыңыз — көмектесемін", F_H2, ACCENT, 0)]), W / 2, 1160, tt - .35, .3)

# ---------------------------------------------------------------- timeline
B = [0.0, 4.0, 8.4, 12.3, 16.2, 21.4, 26.0, 30.8, 35.2, 41.0, 45.6, 49.7, 52.8, 56.9]
T = [vmap(x) for x in B]
VOICE_END = vmap(59.904)
TOTAL = VOICE_END + 0.45
T.append(TOTAL)
g = "grad"
SC = [
    Hook(T[0], T[1]),
    VideoCard(T[1], T[2], V1, 1.0, 1.0, 1.0, 1.05, (295, 260), (295, 330),
              [([("Бір клиенттің", "h1", INK), ("нақты оқиғасы", "h1", INK)], .3)], warm=.5),
    ShotCard(T[2], T[3], SHOT_MAR,
             [([("Наурыз, 2026", "big", g)], .35), ([("банк шоты жабылды", "h2", INK)], .75)], warm=.5),
    VideoCard(T[3], T[4], V1, 8.0, 1.0, 1.0, 1.08, (295, 420), (295, 560),
              [([("Содан бері — шот жабық", "h1", INK)], .3), ([("Жалға беру бизнесі · табыс тоқтады", "sm", MUTED)], .8)],
              warm=0.0, sat=.85),
    VideoCard(T[4], T[5], V2, 0.5, 1.0, 1.0, 1.12, (295, 330), (295, 360),
              [([("Барлық жерге барды", "h1", INK)], .3), ([("бәрі видеоға жазылған", "h2", ACCENT)], .9)],
              warm=0.0, blur=V2_BLUR, card_h=900),
    Route(T[5], T[6]),
    VideoCard(T[6], T[7], V2, 6.0, 1.0, 1.0, 1.3, (295, 330), (245, 80),
              [([("125 543 ₸", "big", g)], .9), ([("«қарыз» деп арест", "h2", INK)], 1.3)],
              warm=0.0, blur=V2_BLUR, card_h=900),
    VideoCard(T[7], T[8], V1, 15.5, .6, 1.0, 1.1, (295, 600), (280, 700),
              [([("Не істерін білмей,", "h1", INK)], .3), ([("үмітін үзді", "h1", MUTED)], .8)],
              warm=0.0, sat=.35),
    Work(T[8], T[9], [([("Бірақ бұл —", "h1", INK)], .4), ([("үлкен проблема емес", "big2", g)], 1.1)], icon="spark", acc_start=0),
    Work(T[9], T[10], [([("Мәселе тек", "h1", INK)], .3), ([("салық есептілігінде", "big2", g)], .8)], icon="doc", acc_start=5),
    Work(T[10], T[11], [([("Отырып, бәрін зерттедім", "h1", INK)], .2)],
         checks=[("Есептілікті тексердім", .8), ("Қатені таптым", 2.0)], acc_start=10),
    Work(T[11], T[12], [([("Қай жерде екенін түсіндім", "h1", INK)], .2)],
         checks=[("Бәрін түзеттім", .6), ("Тапсырдым", 1.5)], acc_start=14),
    ShotCard(T[12], T[13], SHOT_OPEN,
             [([("Бүгін таңертең", "h1", INK)], .9), ([("ШОТ АШЫЛДЫ", "big", g)], 1.3)], warm=1.0, cy=720, z1=1.06),
    Finale(T[13], T[14], SHOT_THANKS,
           [([("Клиент те разы,", "h1", INK)], .3), ([("мен де разымын", "h1", g)], .7)], warm=1.0, cy=760),
]
TR = 0.4  # transition length

def render_at(i, t):
    return SC[i].frame(t - SC[i].t0)

def compose(t):
    i = max(j for j, s in enumerate(SC) if s.t0 <= t + 1e-9)
    s = SC[i]
    if i + 1 < len(SC) and t > s.t1 - TR / 2:
        nxt = SC[i + 1]
        a = render_at(i, t); b = render_at(i + 1, max(t, nxt.t0 - TR / 2))
        p = ease((t - (s.t1 - TR / 2)) / TR)
        kind = i % 2
        if kind == 0:  # zoom-fade
            z = 1.05 - .05 * p
            bb = b.resize((int(W * z), int(H * z)), Image.BICUBIC).crop(
                (int((W * z - W) / 2), int((H * z - H) / 2), int((W * z - W) / 2) + W, int((H * z - H) / 2) + H))
            f = Image.blend(a, bb, p)
        else:          # soft slide-up
            off = int(90 * (1 - p))
            bb = a.copy(); bb.paste(b, (0, off))
            f = Image.blend(a, bb, p)
        return f
    return render_at(i, t)

def overlay_logo(f, t):
    end_fade = 1 - ease((t - (TOTAL - 1.6)) / .35)
    a = np.array(LOGO); a[..., 3] = (a[..., 3] * ease(t / .4 + .2) * end_fade).astype(np.uint8)
    f.alpha_composite(Image.fromarray(a), (int(W / 2 - LOGO.width / 2), 120))
    return f

def main():
    nframes = int(round(TOTAL * FPS))
    print(f"total {TOTAL:.2f}s, {nframes} frames; scenes:",
          " ".join(f"{s.t0:.2f}" for s in SC), flush=True)
    voice = os.path.join(SRC, "voice.m4a")
    af = (f"[1:a]atrim=0:{CUTS[0][0]},asetpts=N/SR/TB[a];[1:a]atrim={CUTS[0][1]}:{CUTS[1][0]},asetpts=N/SR/TB[b];"
          f"[1:a]atrim={CUTS[1][1]},asetpts=N/SR/TB[c];[a][b][c]concat=n=3:v=0:a=1,atempo={TEMPO},"
          f"highpass=f=70,acompressor=threshold=-22dB:ratio=2.5:attack=8:release=180,"
          f"loudnorm=I=-14:TP=-1.5:LRA=9,afade=t=out:st={VOICE_END - .25:.2f}:d=0.6,apad[aout]")
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-i", voice, "-filter_complex", af, "-map", "0:v", "-map", "[aout]",
                           "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-pix_fmt", "yuv420p", "-profile:v", "high",
                           "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest", "-movflags", "+faststart", OUT],
                          stdin=subprocess.PIPE)
    for n in range(nframes):
        t = n / FPS
        for s in SC:  # lazy prepare / release
            live = s.t0 - TR - .1 <= t <= s.t1 + TR
            if live and s.cache is None: s.prepare()
            elif not live and s.cache is not None: s.release()
        f = overlay_logo(compose(t), t)
        ff.stdin.write(f.convert("RGB").tobytes())
        if n % 150 == 0: print(f"  frame {n}/{nframes}", flush=True)
    ff.stdin.close(); ff.wait()

if __name__ == "__main__":
    if len(sys.argv) > 3 and sys.argv[3] == "--stills":
        for s in SC: s.prepare()
        os.makedirs(OUT, exist_ok=True)
        for k, s in enumerate(SC):
            for frac in (.85,):
                t = s.t0 + s.dur * frac
                overlay_logo(compose(t), t).convert("RGB").save(f"{OUT}/s{k:02d}.jpg", quality=85)
    else:
        main()
