import json, subprocess, sys, os, re, glob
import numpy as np
from scipy.io import wavfile
from PIL import Image, ImageDraw, ImageFont
W,H,FPS=1080,1920,30; XF=0.3
DL='/tmp/claude-0/s/730498199145/scratchpad/dl'
FD='/usr/share/fonts/opentype/inter/'
cfg=json.load(open(sys.argv[1])); name=cfg['name']; wd=os.path.join(os.path.dirname(sys.argv[1]),name); os.makedirs(wd,exist_ok=True)
def run(c): r=subprocess.run(c,capture_output=True,text=True); 
def sh(c):
    r=subprocess.run(c,capture_output=True,text=True)
    if r.returncode: print(r.stderr[-3000:]); sys.exit(1)
    return r.stderr
# 1) render segments
segs=cfg['segments']; durs=[]
for i,s in enumerate(segs):
    clip,st,du,sp,noisy=s['clip'],s['start'],s['dur'],s.get('speed',1.0),s.get('noisy',False)
    src=glob.glob(f'{DL}/{clip}/*.mp4')[0]; out=f'{wd}/s{i:02d}.mp4'
    # measure segment loudness, then set level: clean ambience -30 dB mean, noisy ones pushed down to -42 dB
    st_=sh(['ffmpeg','-hide_banner','-ss',str(st),'-t',str(du),'-i',src,'-af','volumedetect','-vn','-f','null','-'])
    mv=float(re.search(r'mean_volume: (-?[\d.]+)',st_).group(1))
    target=-42 if noisy else -30; g=min(target-mv,18)
    vf=(f"setpts=PTS/{sp},fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
        f"eq=saturation=1.04:contrast=1.02,colorbalance=rs=0.02:bs=-0.02,format=yuv420p")
    af=f"atempo={sp},volume={g}dB,aresample=44100,aformat=channel_layouts=stereo,afade=t=in:d=0.08,afade=t=out:st={du/sp-0.1}:d=0.1"
    sh(['ffmpeg','-y','-ss',str(st),'-t',str(du),'-i',src,'-vf',vf,'-af',af,'-c:v','libx264','-preset','veryfast','-crf','16','-c:a','pcm_s16le','-ar','44100','-f','mov',out])
    durs.append(du/sp)
# 2) xfade chain
n=len(segs); inp=[]; [inp.extend(['-i',f'{wd}/s{i:02d}.mp4']) for i in range(n)]
fc=[]; off=0; lv='[0:v]'; la='[0:a]'; starts=[0]
for i in range(1,n):
    off+=durs[i-1]-XF; starts.append(off)
    tr=segs[i].get('trans','fade')
    fc.append(f"{lv}[{i}:v]xfade=transition={tr}:duration={XF}:offset={off:.3f}[v{i}]")
    fc.append(f"{la}[{i}:a]acrossfade=d={XF}:c1=tri:c2=tri[a{i}]"); lv=f'[v{i}]'; la=f'[a{i}]'
total=off+durs[-1]; print(name,'total',round(total,2))
sh(['ffmpeg','-y',*inp,'-filter_complex',';'.join(fc),'-map',lv,'-map',la,'-c:v','libx264','-preset','veryfast','-crf','16','-c:a','pcm_s16le','-f','mov',f'{wd}/base.mov'])
# 3) music with per-segment ducking: quieter under clean kitchen sound, fuller over noisy parts
sr,mu=wavfile.read(cfg['music']); mu=mu.astype(np.float32)/32768
N=int(total*sr); mu=mu[:N]; env=np.full(N,0.0)
for i,s in enumerate(segs):
    a=int(starts[i]*sr); b=int((starts[i]+durs[i])*sr); env[a:b]=np.maximum(env[a:b],0.85 if s.get('noisy') else 0.45)
k=int(0.4*sr); env=np.convolve(env,np.ones(k)/k,mode='same')
mu=mu*env[:,None]*0.5
fo=int(2*sr); mu[-fo:]*=np.linspace(1,0,fo)[:,None]
wavfile.write(f'{wd}/music.wav',sr,(mu*32767).astype(np.int16))
# 4) caption + brand overlays (light story theme, Inter)
def font(w,s): return ImageFont.truetype(FD+w,s)
def rr(d,box,r,fill,outline=None,width=0): d.rounded_rectangle(box,r,fill=fill,outline=outline,width=width)
def grad(w,h):
    cols=[(0x4f,0x9f,0xb8),(0x7b,0x6c,0xc8),(0xc0,0x6a,0xae)]; im=Image.new('RGBA',(w,h))
    for x in range(w):
        t=x/(w-1)*2; j=min(int(t),1); f=t-j; c=tuple(int(cols[j][q]*(1-f)+cols[j+1][q]*f) for q in range(3))
        ImageDraw.Draw(im).line([(x,0),(x,h)],fill=c+(255,))
    return im
def brand():
    im=Image.new('RGBA',(W,H)); d=ImageDraw.Draw(im)
    f1=font('InterDisplay-ExtraBold.otf',46); f2=font('Inter-SemiBold.otf',22)
    t1='Moldir Bolebay'; t2='САЛЫҚ БОЙЫНША КЕҢЕСШІ'
    w1=d.textlength(t1,font=f1); w2=d.textlength(t2,font=f2)+ 22*0.0
    bw=int(max(w1,w2)+90); x0=(W-bw)//2; y0=110
    rr(d,(x0,y0,x0+bw,y0+118),40,(253,251,255,235))
    m=Image.new('L',(W,H)); ImageDraw.Draw(m).text(((W-w1)/2,y0+14),t1,font=f1,fill=255)
    g=grad(int(w1)+4,70); gl=Image.new('RGBA',(W,H)); gl.paste(g,(int((W-w1)/2),y0+14))
    im=Image.composite(gl,im,m); d=ImageDraw.Draw(im)
    d.text(((W-w2)/2,y0+74),t2,font=f2,fill=(0x26,0x22,0x38,230))
    im.save(f'{wd}/brand.png')
def caption(i,text,sub=None):
    im=Image.new('RGBA',(W,H)); d=ImageDraw.Draw(im)
    sz=68
    while True:
        f1=font('InterDisplay-ExtraBold.otf',sz)
        if d.textlength(text,font=f1)<=W-260 or sz<=44: break
        sz-=2
    f2=font('Inter-SemiBold.otf',38)
    w1=d.textlength(text,font=f1); w2=d.textlength(sub,font=f2) if sub else 0
    bw=int(max(w1,w2)+110); bh=150+(62 if sub else 0); x0=(W-bw)//2; y0=1400
    sh_=Image.new('RGBA',(W,H)); ImageDraw.Draw(sh_).rounded_rectangle((x0+4,y0+10,x0+bw+4,y0+bh+10),44,fill=(38,34,56,60))
    from PIL import ImageFilter; im=Image.alpha_composite(im,sh_.filter(ImageFilter.GaussianBlur(14))); d=ImageDraw.Draw(im)
    rr(d,(x0,y0,x0+bw,y0+bh),44,(253,251,255,240))
    g=grad(120,8); im.paste(g,((W-120)//2,y0+26),g); d=ImageDraw.Draw(im)
    d.text(((W-w1)/2,y0+48+(68-sz)*0.5),text,font=f1,fill=(0x26,0x22,0x38,255))
    if sub: d.text(((W-w2)/2,y0+138),sub,font=f2,fill=(0x66,0x50,0xb4,255))
    im.save(f'{wd}/cap{i}.png')
brand()
caps=cfg['captions']
for i,c in enumerate(caps): caption(i,c['text'],c.get('sub'))
# 5) final composite
inp=['-i',f'{wd}/base.mov','-i',f'{wd}/music.wav','-loop','1','-t',f'{total:.3f}','-i',f'{wd}/brand.png']
if cfg.get('brand',True):
    fc=[f"[2:v]format=rgba,fade=t=in:st=0.2:d=0.6:alpha=1[br]","[0:v][br]overlay=0:0[b0]"]; lv='[b0]'
else:
    fc=[]; lv='[0:v]'
for i,c in enumerate(caps):
    a=round(starts[c['seg']]+c.get('off',0.25),3) if 'seg' in c else c['at']; b=a+c['len']
    inp+=['-loop','1','-t',f'{total:.3f}','-i',f'{wd}/cap{i}.png']; k=3+i
    fc.append(f"[{k}:v]format=rgba,fade=t=in:st={a}:d=0.35:alpha=1,fade=t=out:st={b-0.35}:d=0.35:alpha=1[c{i}]")
    fc.append(f"{lv}[c{i}]overlay=0:0:enable='between(t,{a},{b})'[o{i}]"); lv=f'[o{i}]'
fc.append(f"{lv}fade=t=out:st={total-0.6:.3f}:d=0.6[vout]")
fc.append(f"[0:a]highpass=f=70,afade=t=out:st={total-1.2:.3f}:d=1.2[ka];[ka][1:a]amix=inputs=2:normalize=0,alimiter=limit=0.9,loudnorm=I=-16:TP=-1.5:LRA=11[aout]")
out=cfg['out']
sh(['ffmpeg','-y',*inp,'-filter_complex',';'.join(fc),'-map','[vout]','-map','[aout]','-t',f'{total:.3f}',
    '-c:v','libx264','-preset','slow','-crf','19','-profile:v','high','-pix_fmt','yuv420p','-r','30','-c:a','aac','-b:a','192k','-ar','44100','-movflags','+faststart',out])
print('done',out)
