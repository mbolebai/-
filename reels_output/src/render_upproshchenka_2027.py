import subprocess, sys, math, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
SPEED = 1.04
PIECES = [(0.15, 8.05), (8.85, 26.95), (27.45, 36.90), (37.70, 48.75), (53.65, 61.95)]
BASE = "base.mov"
END_CARD = 1.6

def M(t):
    """original-footage time -> output time"""
    off = 0.0
    for a, b in PIECES:
        if t < a:
            return off / SPEED
        if t <= b:
            return (off + t - a) / SPEED
        off += b - a
    return off / SPEED

BASE_DUR = sum(b - a for a, b in PIECES) / SPEED
TOTAL = BASE_DUR + END_CARD
NFR = int(round(TOTAL * FPS))

# ---------- palette ----------
NAVY = (11, 26, 48)
NAVY2 = (21, 42, 76)
NAVY3 = (30, 56, 98)
GOLD = (196, 160, 98)
GOLD_L = (222, 193, 136)
WHITE = (255, 255, 255)
MUTED = (178, 190, 210)

FD = "/usr/share/fonts/opentype/inter/"
def F(w, s): return ImageFont.truetype(FD + {"r": "Inter-Regular.otf", "m": "Inter-Medium.otf", "s": "Inter-SemiBold.otf",
                                            "b": "Inter-Bold.otf", "x": "InterDisplay-ExtraBold.otf",
                                            "d": "InterDisplay-Bold.otf"}[w], s)

def layer(): return Image.new("RGBA", (W, H), (0, 0, 0, 0))

def text_spaced(d, xy, txt, font, fill, spacing=0, anchor="mm"):
    """letter-spaced text, centred on xy"""
    if spacing == 0:
        d.text(xy, txt, font=font, fill=fill, anchor=anchor); return
    widths = [font.getlength(c) for c in txt]
    tot = sum(widths) + spacing * (len(txt) - 1)
    x = xy[0] - tot / 2
    for c, w_ in zip(txt, widths):
        d.text((x, xy[1]), c, font=font, fill=fill, anchor="lm"); x += w_ + spacing

def card_bg():
    im = Image.new("RGBA", (W, H))
    g = np.linspace(0, 1, H)[:, None]
    top, bot = np.array(NAVY), np.array((16, 36, 66))
    arr = (top * (1 - g) + bot * g)[:, None, :].repeat(W, 1).reshape(H, W, 3)
    # soft vignette glow in upper centre
    yy, xx = np.mgrid[0:H, 0:W]
    glow = np.exp(-(((xx - W / 2) / 600) ** 2 + ((yy - 700) / 700) ** 2)) * 14
    arr = np.clip(arr + glow[..., None] * np.array([0.6, 0.8, 1.2]), 0, 255)
    im = Image.fromarray(np.dstack([arr, np.full((H, W), 255)]).astype(np.uint8), "RGBA")
    d = ImageDraw.Draw(im)
    d.rectangle([44, 44, W - 45, H - 45], outline=GOLD + (110,), width=2)
    d.rectangle([56, 56, W - 57, H - 57], outline=GOLD + (45,), width=1)
    return im

def brand(d, y=170, on_card=True):
    f1, f2 = F("b", 26), F("m", 21)
    t1, t2 = "MOLDIR BOLEBAY", "САЛЫҚ БОЙЫНША КЕҢЕСШІ"
    w = max(f1.getlength(t1) + 4 * len(t1), f2.getlength(t2) + 3 * len(t2)) + 70
    if not on_card:
        d.rounded_rectangle([W / 2 - w / 2, y - 40, W / 2 + w / 2, y + 40], 40, fill=NAVY + (215,), outline=GOLD + (200,), width=2)
    text_spaced(d, (W / 2, y - 12), t1, f1, WHITE, 4)
    text_spaced(d, (W / 2, y + 17), t2, f2, GOLD_L, 3)

def header(d, y, txt):
    text_spaced(d, (W / 2, y), txt, F("s", 30), GOLD_L, 5)
    d.line([W / 2 - 60, y + 36, W / 2 + 60, y + 36], fill=GOLD, width=3)

# ---------- elements: (image, t_in) ; card = bg + list of elements ----------
class Card:
    def __init__(self, t0, t1):
        self.t0, self.t1 = t0, t1
        self.bg = card_bg(); brand(ImageDraw.Draw(self.bg))
        self.els = []
    def el(self, t_in=None):
        im = layer(); self.els.append([im, self.t0 if t_in is None else t_in]); return ImageDraw.Draw(im)

def book_icon(d, cx, cy, s=1.0):
    w, h = 190 * s, 240 * s
    d.rounded_rectangle([cx - w / 2 + 14, cy - h / 2 + 14, cx + w / 2 + 14, cy + h / 2 + 14], 14, fill=(5, 14, 28, 180))
    d.rounded_rectangle([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], 14, fill=NAVY3 + (255,), outline=GOLD + (255,), width=3)
    d.rectangle([cx - w / 2, cy - h / 2, cx - w / 2 + 26 * s, cy + h / 2], fill=GOLD + (255,))
    d.rectangle([cx - w / 2 + 50 * s, cy - h / 2 + 40 * s, cx + w / 2 - 24 * s, cy - h / 2 + 100 * s], outline=GOLD_L + (255,), width=2)
    d.text((cx + 13 * s, cy - h / 2 + 70 * s), "САЛЫҚ\nКОДЕКСІ", font=F("b", int(20 * s)), fill=GOLD_L, anchor="mm", align="center", spacing=4)
    for i in range(4):
        yy = cy + 10 * s + i * 22 * s
        d.line([cx - w / 2 + 50 * s, yy, cx + w / 2 - 24 * s - (40 * s if i == 3 else 0), yy], fill=MUTED + (160,), width=3)

def check(d, cx, cy, r=26, ok=True):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=GOLD + (255,) if ok else (0, 0, 0, 0), outline=GOLD + (255,), width=3)
    if ok:
        d.line([cx - 11, cy + 1, cx - 3, cy + 10, cx + 13, cy - 9], fill=NAVY + (255,), width=6, joint="curve")
    else:
        d.line([cx - 11, cy, cx + 11, cy], fill=GOLD + (255,), width=5)

def panel(d, box, gold=False, fill=NAVY2):
    d.rounded_rectangle(box, 22, fill=fill + (245,), outline=(GOLD if gold else (60, 84, 124)) + (255,), width=3 if gold else 2)

cards = []

# CA1 — Tax Code Article 726
c = Card(M(8.05), M(14.75)); cards.append(c)
d = c.el(); header(d, 330, "ҚР САЛЫҚ КОДЕКСІ")
d = c.el(M(9.4)); book_icon(d, W / 2, 560)
d = c.el(M(9.8)); d.text((W / 2, 800), "726-БАП", font=F("x", 150), fill=WHITE, anchor="mm")
d = c.el(M(11.5))
d.text((W / 2, 925), "Оңайлатылған декларация негізіндегі", font=F("m", 42), fill=MUTED, anchor="mm")
d.text((W / 2, 980), "арнаулы салық режимі", font=F("m", 42), fill=MUTED, anchor="mm")
d = c.el(M(13.3))
panel(d, [190, 1060, 890, 1290], gold=True)
d.text((W / 2, 1110), "Базалық салық ставкасы", font=F("s", 38), fill=WHITE, anchor="mm")
d.text((W / 2, 1210), "4%", font=F("x", 140), fill=GOLD_L, anchor="mm")

# CA2 — maslikhat range 2%–4%–6%
c = Card(M(20.75), M(27.6)); cards.append(c)
d = c.el(); header(d, 330, "МӘСЛИХАТ ШЕШІМІ · 726-БАП")
d.text((W / 2, 460), "Ставканы 50%-ға дейін", font=F("b", 56), fill=WHITE, anchor="mm")
d.text((W / 2, 530), "көбейтуге не азайтуға болады", font=F("b", 56), fill=WHITE, anchor="mm")
xL, xC, xR, yb = 190, W / 2, 890, 820
d = c.el(M(21.0))
d.line([xL, yb, xR, yb], fill=(70, 96, 140, 255), width=8)
d.ellipse([xC - 70, yb - 70, xC + 70, yb + 70], fill=GOLD + (255,))
d.text((xC, yb), "4%", font=F("x", 64), fill=NAVY, anchor="mm")
d.text((xC, yb + 120), "базалық", font=F("m", 34), fill=MUTED, anchor="mm")
for x, t, lbl, num in [(xL, M(22.4), "−50%", "2%"), (xR, M(24.9), "+50%", "6%")]:
    d = c.el(t)
    d.line([min(x, xC) + (70 if x > xC else 60), yb, max(x, xC) - (70 if x < xC else 60), yb], fill=GOLD + (255,), width=8)
    d.ellipse([x - 58, yb - 58, x + 58, yb + 58], fill=NAVY2 + (255,), outline=GOLD + (255,), width=4)
    d.text((x, yb), num, font=F("x", 52), fill=GOLD_L, anchor="mm")
    d.text((x, yb + 120), lbl, font=F("b", 40), fill=WHITE, anchor="mm")
d = c.el(M(24.3))
panel(d, [150, 1050, 930, 1250], gold=True)
d.text((W / 2, 1110), "Ставка аралығы", font=F("s", 38), fill=MUTED, anchor="mm")
d.text((W / 2, 1190), "2%  —  6%", font=F("x", 84), fill=GOLD_L, anchor="mm")

# CA3 — 1 December deadline
c = Card(M(29.3), M(34.95)); cards.append(c)
d = c.el(); header(d, 330, "МӘСЛИХАТ ШЕШІМІНІҢ МЕРЗІМІ")
d = c.el(M(29.6))
cx, cy = W / 2, 640
d.rounded_rectangle([cx - 190 + 14, cy - 210 + 14, cx + 190 + 14, cy + 210 + 14], 26, fill=(5, 14, 28, 170))
d.rounded_rectangle([cx - 190, cy - 210, cx + 190, cy + 210], 26, fill=(244, 241, 234, 255))
d.rounded_rectangle([cx - 190, cy - 210, cx + 190, cy - 90], 26, fill=NAVY3 + (255,))
d.rectangle([cx - 190, cy - 120, cx + 190, cy - 90], fill=NAVY3 + (255,))
for rx in (cx - 100, cx + 100):
    d.rounded_rectangle([rx - 12, cy - 240, rx + 12, cy - 180], 10, fill=GOLD + (255,))
text_spaced(d, (cx, cy - 148), "ЖЕЛТОҚСАН", F("b", 40), GOLD_L, 4)
d.text((cx, cy + 50), "1", font=F("x", 230), fill=NAVY, anchor="mm")
d = c.el(M(31.0))
panel(d, [130, 960, 950, 1230])
check(d, 215, 1095, 30, ok=False)
d.text((275, 1055), "Көптеген облыстарда", font=F("s", 44), fill=WHITE, anchor="lm")
d.text((275, 1135), "шешім — ЖОҚ", font=F("x", 64), fill=GOLD_L, anchor="lm")

# CA4 — regions that decided
c = Card(M(36.55), M(44.6)); cards.append(c)
d = c.el(); header(d, 330, "ШЕШІМ ШЫҒАРҒАН ОБЛЫСТАР")
d.text((W / 2, 450), "Әзірге тек жекелеген өңірлер", font=F("b", 52), fill=WHITE, anchor="mm")
regs = [("Маңғыстау облысы", 39.9), ("Қостанай облысы", 41.2), ("Ақмола облысы", 41.9),
        ("Павлодар облысы", 42.6), ("Солтүстік Қазақстан облысы", 43.6)]
for i, (r, t) in enumerate(regs):
    d = c.el(M(t))
    y = 580 + i * 128
    panel(d, [130, y - 50, 950, y + 50])
    check(d, 200, y, 28)
    d.text((255, y), r, font=F("s", 46), fill=WHITE, anchor="lm")
d = c.el(M(37.0))
y = 580 + 5 * 128 + 10
d.rounded_rectangle([130, y - 50, 950, y + 50], 22, outline=(90, 110, 150, 255), width=2)
check(d, 200, y, 28, ok=False)
d.text((255, y), "Қызылорда облысы — шешім жоқ", font=F("s", 38), fill=MUTED, anchor="lm")

# CA5 — 2% vs 4% comparison
c = Card(M(46.3), M(55.0)); cards.append(c)
d = c.el(); header(d, 330, "САЛЫСТЫРУ · 2027")
d.text((W / 2, 450), "Упрощёнка ставкасы", font=F("b", 56), fill=WHITE, anchor="mm")
d = c.el(M(46.5))
panel(d, [110, 540, 525, 1010])
d.text((317, 610), "Шешім", font=F("s", 38), fill=MUTED, anchor="mm")
d.text((317, 660), "шығарған өңірлер", font=F("s", 38), fill=MUTED, anchor="mm")
d.text((317, 820), "2–3%", font=F("x", 118), fill=WHITE, anchor="mm")
d = c.el(M(53.7))
panel(d, [555, 540, 970, 1010], gold=True)
d.text((762, 610), "Шешім", font=F("s", 38), fill=MUTED, anchor="mm")
d.text((762, 660), "шықпаған өңірлер", font=F("s", 38), fill=MUTED, anchor="mm")
d.text((762, 820), "4%", font=F("x", 150), fill=GOLD_L, anchor="mm")
d = c.el(M(54.3))
panel(d, [110, 1050, 970, 1270])
d.text((W / 2, 1100), "Мысалы, 10 млн ₸ табыс:", font=F("s", 40), fill=MUTED, anchor="mm")
d.text((W / 2, 1185), "200 000 ₸  →  400 000 ₸", font=F("x", 64), fill=GOLD_L, anchor="mm")

# End card
endc = Card(BASE_DUR - 0.05, TOTAL + 1);
endc.bg = card_bg()
d = endc.el()
d.text((W / 2, 860), "Moldir Bolebay", font=F("d", 110), fill=WHITE, anchor="mm")
d.line([W / 2 - 120, 950, W / 2 + 120, 950], fill=GOLD, width=3)
text_spaced(d, (W / 2, 1010), "САЛЫҚ БОЙЫНША КЕҢЕСШІ", F("s", 38), GOLD_L, 6)
cards.append(endc)

# ---------- overlays on the talking-head shot ----------
footage_overlays = []   # (image, t0, t1)
im = layer(); d = ImageDraw.Draw(im); brand(d, 170, on_card=False)
brand_pill = im
# hook
im = layer(); d = ImageDraw.Draw(im)
d.rounded_rectangle([150, 250, 930, 500], 26, fill=NAVY + (228,), outline=GOLD + (255,), width=3)
text_spaced(d, (W / 2, 300), "УПРОЩЁНКА · 2027", F("s", 32), GOLD_L, 5)
d.text((W / 2 - 150, 410), "2%", font=F("x", 120), fill=WHITE, anchor="mm")
d.text((W / 2, 410), "→", font=F("b", 80), fill=GOLD, anchor="mm")
d.text((W / 2 + 150, 410), "4%", font=F("x", 120), fill=GOLD_L, anchor="mm")
footage_overlays.append((im, M(0.15), M(7.9)))
# Kyzylorda callout
im = layer(); d = ImageDraw.Draw(im)
d.rounded_rectangle([150, 1030, 930, 1190], 24, fill=NAVY + (235,), outline=GOLD + (255,), width=3)
d.text((W / 2, 1085), "ҚЫЗЫЛОРДА ОБЛЫСЫ", font=F("x", 60), fill=GOLD_L, anchor="mm")
d.text((W / 2, 1148), "мәслихат шешімі әлі жоқ", font=F("m", 36), fill=WHITE, anchor="mm")
footage_overlays.append((im, M(35.6), M(36.9)))
# final 4% callout
im = layer(); d = ImageDraw.Draw(im)
d.rounded_rectangle([290, 1060, 790, 1290], 26, fill=NAVY + (235,), outline=GOLD + (255,), width=3)
d.text((W / 2, 1110), "2027 · базалық ставка", font=F("s", 34), fill=MUTED, anchor="mm")
d.text((W / 2, 1210), "4%", font=F("x", 130), fill=GOLD_L, anchor="mm")
footage_overlays.append((im, M(60.3), BASE_DUR))

# ---------- subtitles ----------
# '*' marks a key word / number (larger, gold, pill card for numbers)
SUBS = [
    (0.15, 2.30, "*2027* жылы *упрощёнка* режимінде"),
    (2.30, 4.90, "жұмыс істейтін кәсіпкерлердің салық ставкасы"),
    (4.90, 8.05, "*2%* емес, *4%* болып өзгеруі мүмкін"),
    (8.85, 11.45, "Салық кодексінің *726-бабына* сәйкес,"),
    (11.45, 14.70, "оңайлатылған декларация ставкасы *4%* болып белгіленген"),
    (14.80, 16.70, "Алайда жергілікті *мәслихат*"),
    (16.70, 20.90, "жыл сайын *1 желтоқсанға* дейін шешім қабылдап,"),
    (20.90, 23.75, "ставканы *50%*-ға көбейте не *50%*-ға азайта алады,"),
    (23.75, 26.95, "яғни *2%* бен *6%* аралығында болады"),
    (27.45, 30.70, "Алайда биыл *1 желтоқсанға* дейін"),
    (30.70, 33.60, "көптеген облыстардың жергілікті *мәслихаты*"),
    (33.60, 34.98, "ешқандай шешім қабылдаған жоқ"),
    (35.00, 36.90, "Біз — *Қызылорда* *облысындамыз*"),
    (37.70, 39.85, "Әзірге тек жекелеген облыстар ғана:"),
    (39.85, 42.65, "*Маңғыстау*, *Қостанай*, *Ақмола*,"),
    (42.65, 44.55, "*Павлодар*, *Солтүстік Қазақстан*"),
    (44.55, 46.55, "облыстарының *мәслихаты* шешім шығарды:"),
    (46.55, 48.75, "ставка *2%* және *3%* болып белгіленді"),
    (53.65, 57.35, "Егер *2027* жылға дейін жаңа шешім шықпаса,"),
    (57.45, 59.20, "қалған өңірлердің барлығында"),
    (59.20, 61.95, "*упрощёнка* *4%* болуы мүмкін"),
]
F_REG, F_KEY, F_NUM = F("b", 56), F("x", 80), F("x", 88)

def render_sub(text):
    toks = []
    for part in text.split(" "):
        key = part.count("*") >= 2
        if key or part.startswith("*") or part.endswith("*") or "*" in part:
            pass
        toks.append(part)
    # merge multi-word keys *a b*
    words, buf = [], None
    for t in toks:
        if buf is not None:
            buf += " " + t
            if "*" in t: words.append(buf); buf = None
            continue
        if t.count("*") == 1: buf = t; continue
        words.append(t)
    items = []
    for wd in words:
        if "*" in wd:
            pre, key, post = wd.split("*")[0], wd.split("*")[1], wd.split("*")[2]
            if pre: items.append((pre, "r"))
            isnum = any(ch.isdigit() for ch in key)
            items.append((key, "n" if isnum else "k"))
            if post: items.append((post, "r", True))
        else:
            items.append((wd, "r"))
    fnt = {"r": F_REG, "k": F_KEY, "n": F_NUM}
    # build lines (max width 900); 'glued' tokens join without space
    lines, cur, cw = [], [], 0
    sp = F_REG.getlength(" ")
    for it in items:
        glue = len(it) == 3
        pad = 28 if it[1] == "n" else 0
        w_ = fnt[it[1]].getlength(it[0]) + pad
        add = w_ + (0 if (glue or not cur) else sp)
        if cur and cw + add > 920 and not glue:
            lines.append((cur, cw)); cur, cw = [], 0; add = w_
        cur.append((it, w_, glue)); cw += add
    if cur: lines.append((cur, cw))
    im = layer(); d = ImageDraw.Draw(im)
    lh = [(110 if any(x[0][1] != "r" for x in ln[0]) else 78) for ln in lines]
    total_h = sum(lh)
    ybot = 1560
    y = ybot - total_h
    maxw = max(cw for _, cw in lines)
    d.rounded_rectangle([W / 2 - maxw / 2 - 40, y - 26, W / 2 + maxw / 2 + 40, ybot + 22], 28, fill=NAVY + (200,))
    d.rounded_rectangle([W / 2 - maxw / 2 - 40, y - 26, W / 2 + maxw / 2 + 40, ybot + 22], 28, outline=GOLD + (120,), width=2)
    for (ln, cw), h_ in zip(lines, lh):
        x = W / 2 - cw / 2
        base = y + h_ * 0.72
        for i, ((txt, kind, *_), w_, glue) in enumerate(ln):
            if i and not glue: x += sp
            if kind == "n":
                f = F_NUM
                bb = f.getbbox(txt, anchor="ls")
                d.rounded_rectangle([x, base + bb[1] - 14, x + w_, base + 14], 18, fill=GOLD + (255,))
                d.text((x + 14, base), txt, font=f, fill=NAVY, anchor="ls")
            elif kind == "k":
                d.text((x, base), txt, font=F_KEY, fill=GOLD_L, anchor="ls")
            else:
                d.text((x, base), txt, font=F_REG, fill=WHITE, anchor="ls")
            x += w_
        y += h_
    # soft shadow
    sh = im.split()[3].filter(ImageFilter.GaussianBlur(10)).point(lambda v: v * 0.5)
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0)); out.putalpha(sh)
    out.alpha_composite(im)
    return out

subs = []
for a, b, t in SUBS:
    subs.append((render_sub(t), M(a), M(b)))

# ---------- sound effects ----------
NUM_T = [0.30, 5.34, 5.92, 9.82, 13.48, 18.46, 20.96, 22.52, 24.28, 24.98, 29.86, 46.70, 47.40, 54.80, 60.40]
KEY_T = [1.50, 16.08, 33.12, 35.72, 40.00, 41.30, 42.00, 42.70, 43.70, 59.20]
SR = 48000
def pop():
    # short dry "click": no pitch sweep, no tonal tail
    n = int(0.022 * SR); t = np.arange(n) / SR
    rs = np.random.RandomState(7)
    noise = rs.randn(n)
    noise = noise - np.convolve(noise, np.ones(6) / 6, mode="same")   # keep only the crisp top end
    env = np.exp(-t * 320)
    body = np.sin(2 * np.pi * 1800 * t) * np.exp(-t * 450)
    return (noise * 0.6 + body * 0.4) * env * 0.16
def tick():
    n = int(0.015 * SR); t = np.arange(n) / SR
    rs = np.random.RandomState(3); noise = rs.randn(n)
    noise = noise - np.convolve(noise, np.ones(5) / 5, mode="same")
    return noise * np.exp(-t * 500) * 0.06
def swell():  # very soft low tone under card transitions
    n = int(0.35 * SR); t = np.arange(n) / SR
    s = np.sin(2 * np.pi * 180 * t) * np.sin(np.pi * t / t[-1]) ** 2 * 0.035
    return s

def build_audio():
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", BASE, "-vn", "-ac", "2", "-ar", str(SR), "-f", "f32le", "voice.raw"], check=True)
    v = np.fromfile("voice.raw", np.float32).reshape(-1, 2)
    N = int(TOTAL * SR) + SR
    out = np.zeros((N, 2), np.float32); out[:len(v)] = v
    def add(sig, t):
        i = int(t * SR); out[i:i + len(sig)] += sig[:max(0, N - i), None]
    for t in NUM_T: add(pop(), max(0, M(t) - 0.02))
    for t in KEY_T: add(tick(), M(t))
    for c in cards: add(swell(), c.t0)
    out = np.clip(out[:int(TOTAL * SR)], -1, 1)
    out.astype(np.float32).tofile("mix.raw")

# ---------- compositing ----------
def ease(x): x = min(max(x, 0), 1); return x * x * (3 - 2 * x)
FADE = 0.25

def card_frame(c, t):
    im = c.bg.copy()
    for el, tin in c.els:
        a = ease((t - tin) / 0.3)
        if a <= 0: continue
        dy = int((1 - a) * 24)
        e = el if a >= 1 else Image.fromarray((np.asarray(el) * np.array([1, 1, 1, a])).astype(np.uint8), "RGBA")
        if dy: e = e.transform(e.size, Image.AFFINE, (1, 0, 0, 0, 1, -dy))
        im.alpha_composite(e)
    return np.asarray(im.convert("RGB")).astype(np.float32)

def over(base, ov, a=1.0):
    arr = np.asarray(ov, dtype=np.float32)
    al = arr[..., 3:4] / 255 * a
    return base * (1 - al) + arr[..., :3] * al

def compose(fr, t):
    on_card = False
    for c in cards:
        a = min(ease((t - c.t0) / FADE), ease((c.t1 - t) / FADE)) if c is not endc else ease((t - c.t0) / 0.35)
        if a > 0:
            cf = card_frame(c, t)
            fr = fr * (1 - a) + cf * a
            if a > 0.5: on_card = True
    if t < BASE_DUR:
        card_a = max([min(ease((t - c.t0) / FADE), ease((c.t1 - t) / FADE)) for c in cards if c is not endc] + [0])
        if card_a < 1:
            fr = over(fr, brand_pill, 1 - card_a)
            for ov, a0, a1 in footage_overlays:
                a = min(ease((t - a0) / 0.3), ease((a1 - t) / 0.3)) * (1 - card_a)
                if a > 0: fr = over(fr, ov, a)
        for ov, a0, a1 in subs:
            a = min(ease((t - a0) / 0.12), ease((a1 + 0.08 - t) / 0.12))
            if a > 0: fr = over(fr, ov, a)
    return fr

def main():
    build_audio()
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", BASE, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                            "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "mix.raw",
                            "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
                            "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-pix_fmt", "yuv420p", "-profile:v", "high",
                            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", "-shortest", sys.argv[1]], stdin=subprocess.PIPE)
    last = None
    fsz = W * H * 3
    for fi in range(NFR):
        t = fi / FPS
        raw = dec.stdout.read(fsz)
        if len(raw) == fsz: last = np.frombuffer(raw, np.uint8).reshape(H, W, 3).astype(np.float32)
        fr = compose(last.copy(), t)
        enc.stdin.write(np.clip(fr, 0, 255).astype(np.uint8).tobytes())
        if fi % 150 == 0: print(f"{fi}/{NFR}", flush=True)
    enc.stdin.close(); enc.wait(); dec.wait()

if __name__ == "__main__":
    if sys.argv[1] == "preview":
        ims = []
        for t in map(float, sys.argv[2:]):
            raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(min(t, BASE_DUR - 0.1)), "-i", BASE, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
            fr = np.frombuffer(raw, np.uint8).reshape(H, W, 3).astype(np.float32)
            ims.append(Image.fromarray(np.clip(compose(fr, t), 0, 255).astype(np.uint8)).resize((540, 960)))
        sheet = Image.new("RGB", (540 * len(ims), 960))
        for i, im in enumerate(ims): sheet.paste(im, (540 * i, 0))
        sheet.save("preview.jpg", quality=88)
    else:
        main()
