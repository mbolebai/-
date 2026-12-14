# Synthesises a calm, warm lo-fi loop (Rhodes-like chords, soft kick, brushed hats, vinyl crackle).
import numpy as np, sys
from scipy.io import wavfile
from scipy.signal import butter, sosfilt
SR=44100; BPM=78; beat=60/BPM
dur=float(sys.argv[2]); seed=int(sys.argv[3]); rng=np.random.default_rng(seed)
N=int(SR*dur); out=np.zeros((N,2))
def note(f,t0,length,amp):
    n=int(length*SR); t=np.arange(n)/SR
    env=np.minimum(1,t/0.01)*np.exp(-t*1.6)
    w=(np.sin(2*np.pi*f*t)+0.35*np.sin(2*np.pi*2*f*t)*np.exp(-t*3)+0.12*np.sin(2*np.pi*3*f*t)*np.exp(-t*5))
    w*=1+0.08*np.sin(2*np.pi*4.5*t)
    s=int(t0*SR); e=min(N,s+n)
    if s>=N: return
    pan=rng.uniform(0.35,0.65)
    out[s:e,0]+=w[:e-s]*env[:e-s]*amp*(1-pan); out[s:e,1]+=w[:e-s]*env[:e-s]*amp*pan
m=lambda k:440*2**((k-69)/12)
if seed==1:   # Fmaj7 - Em7 - Dm9 - Cmaj7 (warm)
    prog=[[53,57,60,64],[52,55,59,62],[50,53,57,60,64],[48,52,55,59]]; bass=[41,40,38,36]
else:         # Ebmaj7 - Dm7 - Cm9 - Bbmaj7 (cozy)
    prog=[[51,55,58,62],[50,53,57,60],[48,51,55,58,62],[46,50,53,57]]; bass=[39,38,36,34]
bar=4*beat; t=0; i=0
while t<dur:
    ch=prog[i%4]
    for j,k in enumerate(ch): note(m(k),t+j*0.018,bar*1.1,0.11)
    note(m(ch[-1]+12),t+2.5*beat,beat*1.5,0.05)
    note(m(bass[i%4]),t,bar,0.22); note(m(bass[i%4]),t+2.5*beat,beat*1.5,0.12)
    t+=bar; i+=1
# drums
def kick(t0):
    n=int(0.35*SR); tt=np.arange(n)/SR; f=50+60*np.exp(-tt*30)
    w=np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-tt*9)*0.35; s=int(t0*SR); e=min(N,s+n)
    if s<N: out[s:e]+=w[:e-s,None]
hp=butter(4,6000,'hp',fs=SR,output='sos')
def hat(t0,a):
    n=int(0.06*SR); w=sosfilt(hp,rng.normal(size=n))*np.exp(-np.arange(n)/SR*60)*a; s=int(t0*SR); e=min(N,s+n)
    if s<N: out[s:e]+=w[:e-s,None]
bp=butter(2,[300,3000],'bp',fs=SR,output='sos')
def snare(t0):
    n=int(0.2*SR); w=sosfilt(bp,rng.normal(size=n))*np.exp(-np.arange(n)/SR*18)*0.07; s=int(t0*SR); e=min(N,s+n)
    if s<N: out[s:e]+=w[:e-s,None]
t=0
while t<dur:
    kick(t); kick(t+2.5*beat); snare(t+beat); snare(t+3*beat)
    for h in range(8): hat(t+h*beat/2+(0.03 if h%2 else 0),0.05 if h%2 else 0.03)
    t+=bar
# crackle + lowpass warmth
cr=np.zeros(N); idx=rng.integers(0,N,int(dur*25)); cr[idx]=rng.uniform(-0.15,0.15,len(idx))
out+=sosfilt(butter(2,2500,'lp',fs=SR,output='sos'),cr)[:,None]
out+=rng.normal(size=(N,2))*0.002
out=sosfilt(butter(2,5200,'lp',fs=SR,output='sos'),out,axis=0)
out/=np.max(np.abs(out))*1.15
f=int(2*SR); out[:f]*=np.linspace(0,1,f)[:,None]; out[-int(2.5*SR):]*=np.linspace(1,0,int(2.5*SR))[:,None]
wavfile.write(sys.argv[1],SR,(out*32767).astype(np.int16))
