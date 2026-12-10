import numpy as np, wave
SR=48000; DUR=49.0; out=np.zeros(int(SR*DUR)); rng=np.random.default_rng(7)
def add(sig,t,g=1.0):
    i=int(t*SR); n=min(len(sig),len(out)-i); out[i:i+n]+=sig[:n]*g
def key():  # mechanical keyboard click
    n=int(.045*SR); tt=np.arange(n)/SR
    noise=rng.standard_normal(n); hp=np.diff(noise,prepend=0)       # bright click
    click=hp*np.exp(-tt*260)*.5
    f=rng.uniform(170,230); thump=np.sin(2*np.pi*f*tt)*np.exp(-tt*90)*.6
    return click+thump
def tick():
    n=int(.02*SR); tt=np.arange(n)/SR
    return np.sin(2*np.pi*rng.uniform(2300,2600)*tt)*np.exp(-tt*400)*.35
def ding(f=1318.5):
    n=int(1.1*SR); tt=np.arange(n)/SR
    s=(np.sin(2*np.pi*f*tt)+.5*np.sin(2*np.pi*f*1.5*tt)+.25*np.sin(2*np.pi*f*2.01*tt))*np.exp(-tt*4.5)
    return s*np.minimum(1,tt/.004)*.35
def pop():
    n=int(.09*SR); tt=np.arange(n)/SR; f=900*np.exp(-tt*25)+260
    return np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-tt*38)*.5
def typed(t,nkeys,span):
    for k in range(nkeys): add(key(),t+span*k/max(1,nkeys)+rng.uniform(-.012,.012),rng.uniform(.8,1))
# calculation rows (same timings as scene.html)
for t0,f in [(24.0,1318.5),(28.3,1568.0)]:
    typed(t0,6,.42)          # 110 000
    typed(t0+.6,3,.3)        # × 2%
    typed(t0+1.2,1,.1)       # =
    for k in range(18):      # count-up ticks, slowing with the ease
        x=k/17; add(tick(),t0+1.4+1.3*(x**.8)*.95,.9)
    add(ding(f),t0+2.7)
# other number reveals: ЕТЖ badge, comparison 2% / 3%, calendar 25
for t in [3.25,32.45,33.65,41.15]: add(pop(),t,.9)
typed(3.35,6,.4)            # 110 000 ₸ on the badge, soft
out/=np.max(np.abs(out)); out*=10**(-9/20)
st=np.stack([out,out],1); pcm=(st*32767).astype(np.int16)
w=wave.open('sfx.wav','wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes()); w.close()
