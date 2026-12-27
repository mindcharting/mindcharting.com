"""Composes the music for /tututu/ from scratch. No samples, nothing copyrighted.
Run: python3 make_music.py <output folder>   (needs numpy, and afconvert on a Mac)"""
import numpy as np, sys, os, wave, subprocess, tempfile
SR=44100; rng=np.random.default_rng(7); SA=293.66
hz=lambda s: SA*2**(s/12)
T=lambda d: np.arange(int(d*SR))/SR
def norm(x): return x/(np.abs(x).max()+1e-9)
def band(x,lo,hi):
    F=np.fft.rfft(x); f=np.fft.rfftfreq(len(x),1/SR)
    return np.fft.irfft(F/(1+(lo/np.maximum(f,1))**4)/(1+(f/hi)**4),len(x))
def fade(x,a=.003,r=.02):
    x=x.copy(); n=int(a*SR); m=int(r*SR)
    x[:n]*=np.linspace(0,1,n); x[-m:]*=np.linspace(1,0,m); return x
# --- instruments ---
def chenda(v=1,p=1):
    t=T(.22); k=p*rng.uniform(.985,1.015)
    x=sum(a*np.sin(2*np.pi*f*k*t+30*k*.01*(1-np.exp(-t/.01)))*np.exp(-t/d) for f,a,d in
      [(335,1,.055),(545,.7,.04),(760,.5,.03),(1130,.35,.02),(1720,.25,.012)])
    x+=band(rng.normal(size=len(t)),900,6500)*np.exp(-t/.007)*1.6
    return fade(norm(x),.0005)*v
def valam(v=1):
    t=T(.5); ph=2*np.pi*np.cumsum(88+45*np.exp(-t/.03))/SR
    x=np.sin(ph)*np.exp(-t/.13)+.35*np.sin(2.3*ph)*np.exp(-t/.05)+.2*band(rng.normal(size=len(t)),200,1800)*np.exp(-t/.01)
    return fade(norm(x),.001)*v
def edakka(s,v=1,d=.3,bend=2.2):
    t=T(d); f=hz(s)*2**((bend*np.exp(-t/.022)-.5*t/d)/12); ph=2*np.pi*np.cumsum(f)/SR
    x=np.sin(ph)*np.exp(-t/.11)+.4*np.sin(2*ph)*np.exp(-t/.06)+.22*np.sin(3.01*ph)*np.exp(-t/.035)
    x+=.25*band(rng.normal(size=len(t)),800,4500)*np.exp(-t/.006)
    return fade(norm(x),.001)*v
MET=[2140,2987,3561,4412,5230,6105,7340,8870]
def thalam(v=1,open_=True):
    t=T(.9 if open_ else .12); d=.24 if open_ else .025
    x=sum(np.sin(2*np.pi*f*rng.uniform(.997,1.003)*t+rng.uniform(0,6))*np.exp(-t/(d*2600/f)) for f in MET)
    x+=band(rng.normal(size=len(t)),3000,11000)*np.exp(-t/.015)*2
    return fade(norm(x),.001)*v
def pluck(s,v=1,d=1.2,bright=1.):
    t=T(d); f=hz(s); x=np.zeros(len(t)); ph=2*np.pi*f*t+.25*np.sin(2*np.pi*5*t)*np.exp(-t/.5)
    for n in range(1,22):
        if n*f>12000: break
        x+=np.sin(n*ph*(1+.00004*n*n))*abs(np.sin(n*np.pi*.14))/n**(1.1/bright)*np.exp(-t*(1.6+.55*n))
    return fade(norm(x),.001,.05)*v
FORM={'kuzhal':[(900,500,1),(1700,600,.9),(3100,900,.6)],'kombu':[(420,300,1),(900,400,.5),(1500,600,.2)],
      'violin':[(290,120,.8),(480,200,1),(1100,500,.6),(2600,900,.55)]}
def body(f,kind): return .12+sum(a*np.exp(-((f-c)/w)**2) for c,w,a in FORM[kind])
def tone(freq,kind,roll=1.,maxn=24):
    ph=2*np.pi*np.cumsum(freq)/SR; x=np.zeros(len(freq))
    for n in range(1,maxn):
        f=n*freq; x+=np.sin(n*ph)*body(f,kind)/n**roll*(f<14000)
    return x
def kuzhal(s,d,v=1,scoop=1.0):
    t=T(d); f=hz(s)*2**((-scoop*np.exp(-t/.025)+.25*np.sin(2*np.pi*5.5*t)*np.clip((t-.15)*5,0,1))/12)
    return fade(norm(tone(f,'kuzhal',.75))*np.exp(-t*.6),.012,min(.05,d/3))*v
def kombu(s0,s1,d,v=1):
    t=T(d); s=s0+(s1-s0)/(1+np.exp(-(t/d-.55)*14))
    return norm(tone(hz(s),'kombu',1.1,14)*np.sin(np.pi*np.clip(t/d,0,1))**.6)*v
def violin(notes,beat):
    """notes: (semitone, beats, loudness); one unbroken line with slides between notes."""
    tot=sum(n[1] for n in notes)*beat; t=T(tot); s=np.zeros(len(t)); a=np.zeros(len(t)); i=0; vib=np.zeros(len(t))
    for k,(p,b,l) in enumerate(notes):
        j=min(len(t),i+int(b*beat*SR)); s[i:j]=p; a[i:j]=l
        u=np.arange(j-i)/SR; vib[i:j]=np.clip((u-.25)*2.2,0,1); i=j
    s[i:]=notes[-1][0]
    def smooth(x,w):
        n=int(w*SR); k=np.hanning(n); k/=k.sum(); m=len(x)+2*n; pad=np.concatenate([np.full(n,x[0]),x,np.full(n,x[-1])])
        L=len(pad)+n; return np.fft.irfft(np.fft.rfft(pad,L)*np.fft.rfft(k,L),L)[n+n//2:n+n//2+len(x)]
    s=smooth(s,.2); a=np.clip(smooth(a,.22),0,None); vib=smooth(vib,.1)
    f=hz(s+vib*.38*np.sin(2*np.pi*5.3*t+.4*np.sin(2*np.pi*.7*t)))
    x=tone(f,'violin',.95,28)
    x=x*(1+.05*np.sin(2*np.pi*5.3*t))+.10*band(rng.normal(size=len(t)),1500,6000)
    return norm(fade(x*a,.08,.5))
# --- mixing ---
class Mix:
    def __init__(s,d): s.b=np.zeros((int(d*SR),2))
    def add(s,x,at,pan=0.,g=1.):
        i=int(at*SR)
        if i<0: i=0
        x=x[:max(0,len(s.b)-i)]; th=(pan+1)*np.pi/4
        s.b[i:i+len(x),0]+=x*np.cos(th)*g; s.b[i:i+len(x),1]+=x*np.sin(th)*g
    def out(s,wet=.16,rt=1.1,peak=.82):
        n=int(rt*1.4*SR); L=len(s.b)+n; o=s.b.copy()
        for c in (0,1):
            ir=band(rng.normal(size=n),250,5000)*np.exp(-6.9*np.arange(n)/SR/rt); ir[:int(.012*SR)]=0; ir/=np.sqrt((ir**2).sum())
            o[:,c]+=wet*np.fft.irfft(np.fft.rfft(s.b[:,c],L)*np.fft.rfft(ir,L),L)[:len(o)]
        o=np.tanh(1.3*o/np.abs(o).max())/np.tanh(1.3); return o*peak
def tanpura(m,d,g=.16):
    t=0; seq=[(-5,0),(0,0),(0,0),(-12,0)]; i=0
    while t<d:
        m.add(pluck(seq[i%4][0]-12,1,4.2,1.35),t,(-.3,.1,.3,0)[i%4],g); t+=.95; i+=1
def loop(fn,lap):
    """Three identical laps; the page loops lap 2, so echoes carry across the join."""
    global rng
    m=Mix(lap*3+1)
    for k in range(3): rng=np.random.default_rng(7); fn(m,k*lap)  # same seed, so every lap is identical
    return m
OUT=sys.argv[1]; os.makedirs(OUT,exist_ok=True); INFO={}
def save(name,o,rms,lap=None):
    r=np.sqrt((o**2).mean()); o=o*min(rms/r,.95/np.abs(o).max()); w=tempfile.mktemp('.wav')
    with wave.open(w,'wb') as f: f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR); f.writeframes((o*32767).astype('<i2').tobytes())
    subprocess.run(['afconvert','-f','m4af','-d','aac','-b','128000',w,f'{OUT}/{name}.m4a'],check=True); os.remove(w)
    print(f"{name:10s} {len(o)/SR:6.2f}s lap={lap} rms={np.sqrt((o**2).mean()):.3f} peak={np.abs(o).max():.2f}")
# 1. keli: the drum call that announces a performance
m=Mix(13); t=.1; gap=.95
while gap>.085: m.add(chenda(1),t,-.2,.8); m.add(valam(1),t,.1,.6) if gap>.3 else None; m.add(thalam(1),t,.4,.22) if gap>.2 else None; t+=gap; gap*=.86
for i in range(26): m.add(chenda(1,1+.05*(i%2)),t,(-.3,.3)[i%2],.35+.5*i/26); t+=.078
m.add(kombu(-5,2,2.4),t-1.9,.3,.4)
for k in (0,.32,.64): m.add(chenda(1),t+.1+k,0,1); m.add(valam(1),t+.1+k,0,.9); m.add(thalam(1),t+.1+k,.3,.4)
end=t+.74+1.6; o=m.out(.22,1.4)[:int(end*SR)]; o[-SR//2:]*=np.linspace(1,0,SR//2)[:,None]; save('keli',o,.13)
# 2. tu-tu-tu: Mohanam. Left calls, right answers, the way Bala and Guna do.
_=None
TU=[[4,4,4,_,7,_,4,_],[2,2,2,_,4,_,2,_],[4,4,4,_,9,_,7,_],[7,7,4,_,2,_,0,_],
    [12,12,12,_,9,_,7,_],[9,9,9,_,7,_,4,_],[7,4,7,_,4,2,4,_],[2,2,2,_,0,_,_,_]]
def tu(e):
    def f(m,o):
        for b,bar in enumerate(TU):
            for i,s in enumerate(bar):
                at=o+(b*8+i)*e; L=b%2==0
                if s is not None:
                    if L: m.add(kuzhal(s,e*.55),at,-.55,.42); m.add(edakka(s,1),at,-.45,.4)
                    else: m.add(edakka(s,1),at,.5,.62); m.add(pluck(s,1,.45),at,.55,.42)
                m.add(chenda(1,1.5),at,.1,.10 if i%2 else .17)
                if i in(0,4): m.add(pluck((-12,-5)[i//4],1,.5),at,0,.42); m.add(valam(1),at,0,.36)
                if i in(2,6): m.add(thalam(1,False),at,.25,.12)
            if b in(3,7):
                for k in range(3): m.add(chenda(1),o+(b*8+5+k)*e+e*.5*(k==2)*0,-.1+.1*k,.32)
    return f
e=60/112/2; lap=64*e; save('tututu',loop(tu(e),lap).out(.12,.7),.11,lap)
# 3. walk: the man comes out, head going back and forth
W=[[0,_,7,_,0,_,7,_],[2,_,9,_,2,_,9,_],[4,_,7,_,4,_,2,_],[0,_,-5,_,0,0,0,_]]
def walk(m,o,e=60/92/2):
    for b,bar in enumerate(W):
        for i,s in enumerate(bar):
            at=o+(b*8+i)*e; side=-.4 if i%4<2 else .4
            if s is not None: m.add(kuzhal(s-12,e*.8,1,3),at,side,.42); m.add(edakka(s,1,.35,5),at,side,.45)
            if i%2==0: m.add(valam(1),at,0,.5)
            else: m.add(chenda(1,1.4),at,side,.16); m.add(thalam(1,False),at,.3,.12)
lap=32*60/92/2; save('walk',loop(walk,lap).out(.14,.8),.11,lap)
# 4. tense: Mayamalavagowla, faster, drums crowding in
X=[[0,0,0,_,1,_,0,_],[4,4,4,_,1,_,0,_],[5,5,5,_,7,_,5,_],[7,7,7,_,8,_,7,_],[8,7,8,7,5,_,4,_],[7,5,7,5,4,_,1,_],[8,8,8,8,7,7,7,7],[11,11,11,11,12,_,_,_]]
def tense(m,o,e=60/142/2):
    for b,bar in enumerate(X):
        for i,s in enumerate(bar):
            at=o+(b*8+i)*e; g=.18+.30*b/7
            if s is not None: m.add(kuzhal(s,e*.6),at,(-.5,.5)[b%2],.38); m.add(edakka(s,1,.22),at,(.4,-.4)[b%2],.5)
            for h in(0,.5): m.add(chenda(1,1+.1*(h>0)),at+h*e,(-.25,.25)[h>0],g*(1 if h==0 else .55))
            if i%2==0: m.add(valam(1),at,0,.42); m.add(thalam(1,False),at,.3,.2)
lap=64*60/142/2; save('tense',loop(tense,lap).out(.12,.7),.12,lap)
# 5. melam: the queue goes in like a temple procession, six-beat Panchari
def crew(m,at,g,p=1):
    for k in range(5): m.add(chenda(1,p*rng.uniform(.95,1.06)),max(0,at+rng.normal(0,.006)),-.8+.4*k,g*.42)
K=[(0,2,4,_,7,_),(9,_,7,_,4,_),(7,9,12,_,9,_),(7,_,4,2,0,_)]
def melam(m,o,e=60/118/2):
    for b in range(8):
        for i in range(12):
            at=o+(b*12+i)*e
            if i%2==0:
                m.add(thalam(1),at,.5,.24); m.add(thalam(1),at+.008,-.5,.2)
                crew(m,at,1. if i in(0,6) else .75)
            elif i in(3,5,9,11) or b%4==3: crew(m,at,.5,1.08)
            if i in(9,10,11) and b%2: crew(m,at+e/2,.45,1.1)
            if i in(0,6,8): m.add(valam(1),at,0,.8)
            if i%2==0:
                s=K[(b*2+i//6)%4] if False else K[b%4]; n=s[i//2]
                if n is not None: m.add(kuzhal(n,e*(3.4 if s[(i//2+1)%6] is None else 1.8)),at,.15,.62)
        if b in(3,7): m.add(kombu(-5,2,e*8),o+(b*12+3)*e,-.4,.55); m.add(kombu(-12,-5,e*8),o+(b*12+3)*e,.4,.4)
lap=96*60/118/2; save('melam',loop(melam,lap).out(.2,1.3),.14,lap)
# 6. violin: Subhapantuvarali, the raga of film heartbreak, then one last small tu-tu-tu
V=[(7,2.5,.8),(8,.5,.8),(7,1,.7),(6,1,.7),(3,2,.8),(1,1,.6),(0,2.5,.7),(0,.5,.0),
   (0,1,.6),(3,1,.75),(6,1,.85),(7,2,.95),(8,.5,.9),(11,1.5,1),(12,3,1),(12,.4,.0),
   (15,1,1),(13,1,1),(12,1.5,.95),(11,.5,.85),(8,1.5,.9),(7,1.5,.8),(6,.5,.75),(8,.5,.8),(7,2,.75),(7,.4,.0),
   (6,1,.7),(3,1.5,.7),(1,.5,.6),(3,.5,.6),(1,1.5,.55),(-1,1,.5),(0,4.5,.5)]
bt=.72; d=sum(n[1] for n in V)*bt; m=Mix(d+4.6); tanpura(m,d); m.add(violin(V,bt),.6,0,.75)
for k,(s,q) in enumerate([(4,0),(4,.34),(0,.9)]): m.add(edakka(s,1,.4),d+1.3+q,0,.5); m.add(pluck(s-12,1,.8),d+1.3+q,0,.25)
o=m.out(.34,2.2); o[-SR:]*=np.linspace(1,0,SR)[:,None]; save('violin',o,.12)
# extra: flush
t=T(4.6); n=rng.normal(size=len(t)); env=np.clip(t/.25,0,1)*np.exp(-np.clip(t-1.6,0,9)/.75)
x=band(n,250,2600)*env*(1+.35*np.sin(2*np.pi*7*t+3*np.sin(2*np.pi*1.7*t))); g=np.zeros(len(t))
for k in range(26):
    a=2.2+k*.075+rng.uniform(0,.05); i=int(a*SR); q=T(.07); y=np.sin(2*np.pi*np.cumsum(rng.uniform(180,420)*(1+4*q))/SR)*np.sin(np.pi*q/.07); g[i:i+len(q)]+=y[:len(g)-i]
m=Mix(4.6); m.add(norm(x),0,0,.8); m.add(g*np.exp(-np.clip(t-2.4,0,9)),0,0,.3); m.add(valam(1),.02,0,.5); o=m.out(.2,.6); o[-SR//2:]*=np.linspace(1,0,SR//2)[:,None]; save('flush',o,.12)
