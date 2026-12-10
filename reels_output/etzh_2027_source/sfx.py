import numpy as np, wave, subprocess, sys
SR=48000; SP=1.2; rng=np.random.default_rng(7)
def lp(x,a):  # one-pole lowpass
    y=np.empty_like(x); s=0.
    for i,v in enumerate(x): s+=a*(v-s); y[i]=s
    return y
def key(v=1.0):
    n=int(.045*SR); t=np.arange(n)/SR
    noise=rng.standard_normal(n); hp=np.diff(noise,prepend=0)          # bright click
    click=lp(hp,.55)*np.exp(-t/.0035)*.55
    f=rng.uniform(150,220); thump=np.sin(2*np.pi*f*t)*np.exp(-t/.010)*.45
    body=lp(noise,.25)*np.exp(-t/.007)*.25
    s=click+thump+body
    return s/np.abs(s).max()*v*rng.uniform(.75,1.0)
def tick(v=1.0):
    n=int(.02*SR); t=np.arange(n)/SR
    f=rng.uniform(2600,3000)
    s=np.sin(2*np.pi*f*t)*np.exp(-t/.0018)+0.4*np.diff(rng.standard_normal(n),prepend=0)*np.exp(-t/.0008)
    return s/np.abs(s).max()*v
DUR=75.52/SP; out=np.zeros(int(DUR*SR)+SR)
def put(sig,t):
    i=int(t/SP*SR); out[i:i+len(sig)]+=sig
# typing bursts: (time, number of key presses)
typing=[(16.6,6),(17.6,3),(18.8,1),(27.0,6),(28.0,2),(29.0,1),(46.2,6),(47.1,3),(48.2,1),
        (55.9,6),(56.7,3),(57.7,1),(59.0,6),(59.5,2),(60.1,1),
        (40.2,2),(41.45,2),(42.7,2),(43.95,2)]
for t0,k in typing:
    t=t0+0.03
    for j in range(k):
        put(key(.9 if j==0 else .7),t); t+=rng.uniform(.055,.085)/1  # in source-time
# counters: (start,duration) — ticks follow ease-out like the numbers
counts=[(19.0,1.2),(29.2,1.0),(48.4,1.1),(57.9,1.0),(60.3,1.0),(62.5,2.3)]
for a,d in counts:
    N=int(14*min(d,1.4)+4) if d<2 else 22
    for k in range(1,N+1):
        y=k/N; tt=a+d*(1-(1-y)**(1/3))
        put(tick(.55 if k<N else .8),tt)
out=out/np.abs(out).max()*0.9
w=wave.open(sys.argv[1],'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
w.writeframes((out*32767).astype(np.int16).tobytes()); w.close()
