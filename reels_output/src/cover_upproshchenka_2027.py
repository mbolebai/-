import sys, numpy as np
from PIL import Image, ImageDraw
exec(open('render.py').read().split('# CA1')[0])
photo = Image.open('cov/g12.3.png').convert('RGB')          # original framing, no zoom/crop
arr = np.asarray(photo).astype(np.float32)
y = np.arange(H)[:, None, None]
a = np.clip((y - 900) / 300, 0, 1) ** 1.3 * 0.94           # navy gradient over the lower part
arr = arr * (1 - a) + np.array(NAVY) * a
im = Image.fromarray(arr.astype(np.uint8)).convert('RGBA')
ov = layer(); d = ImageDraw.Draw(ov)
brand(d, 330, on_card=False)
text_spaced(d, (W / 2, 1110), "УПРОЩЁНКА · 2027", F("s", 40), GOLD_L, 7)
d.line([W / 2 - 70, 1153, W / 2 + 70, 1153], fill=GOLD, width=3)
f = F("x", 200)
w2, wa, w4 = f.getlength("2%"), F("b", 120).getlength("→"), f.getlength("4%")
gap = 36; x = W / 2 - (w2 + wa + w4 + 2 * gap) / 2
d.text((x, 1385), "2%", font=f, fill=WHITE, anchor="ls"); x += w2 + gap
d.text((x, 1360), "→", font=F("b", 120), fill=GOLD, anchor="ls"); x += wa + gap
d.text((x, 1385), "4%", font=f, fill=GOLD_L, anchor="ls")
d.text((W / 2, 1455), "Салық ставкаңыз өзгере ме?", font=F("b", 60), fill=WHITE, anchor="mm")
t = "726-бап  ·  мәслихат шешімі"
fw = F("s", 36).getlength(t)
d.rounded_rectangle([W / 2 - fw / 2 - 34, 1507, W / 2 + fw / 2 + 34, 1573], 33, fill=NAVY2 + (255,), outline=GOLD + (255,), width=2)
d.text((W / 2, 1540), t, font=F("s", 36), fill=GOLD_L, anchor="mm")
sh = ov.split()[3].filter(ImageFilter.GaussianBlur(8)).point(lambda v: v * 0.45)
s_ = Image.new('RGBA', (W, H), (0, 0, 0, 0)); s_.putalpha(sh)
im.alpha_composite(s_); im.alpha_composite(ov)
out = im.convert('RGB')
out.save(sys.argv[1] + '.png'); out.save(sys.argv[1] + '.jpg', quality=95)
grid = out.crop((0, 285, 1080, 1635)).resize((360, 450))
prev = Image.new('RGB', (540 + 360 + 20, 960), (240, 240, 240))
prev.paste(out.resize((540, 960)), (0, 0)); prev.paste(grid, (560, 255))
prev.save('cover_preview.jpg', quality=88)
