import numpy as np, wave, sys
SR=48000; T=52.5; N=int(SR*T)
rng=np.random.default_rng(1)
mus=np.zeros(N); fx=np.zeros(N)
def add(buf,t,sig,g=1.0):
    i=int(t*SR); j=min(N,i+len(sig)); buf[i:j]+=g*sig[:j-i]
def env(n,a=0.005,r=None):
    t=np.arange(n)/SR; e=np.minimum(1,t/a); 
    return e*np.exp(-t/(r if r else n/SR/4))
def pop(f0=500,f1=1100,d=0.09):
    n=int(d*SR);t=np.arange(n)/SR;f=f0+(f1-f0)*t/d
    return np.sin(2*np.pi*np.cumsum(f)/SR)*env(n,0.002,d/3)
def ding(f=1320,d=0.6):
    n=int(d*SR);t=np.arange(n)/SR
    return (np.sin(2*np.pi*f*t)+.4*np.sin(2*np.pi*2*f*t))*env(n,0.003,d/4)/1.4
def thud(d=0.22):
    n=int(d*SR);t=np.arange(n)/SR;f=140*np.exp(-t*8)+50
    return np.sin(2*np.pi*np.cumsum(f)/SR)*env(n,0.002,d/3)
def whoosh(d=0.7):
    n=int(d*SR);w=rng.standard_normal(n)
    k=np.ones(40)/40; w=np.convolve(w,k,'same')
    t=np.arange(n)/n; return w*np.sin(np.pi*t)**2*2.5
def click(): 
    n=int(0.03*SR);return rng.standard_normal(n)*env(n,0.0005,0.006)
D=0.3
P=lambda v:v+D
for v in [0.55,0.8,1.05,2.85,3.1,6.4,6.5,6.6,7.35,7.6,7.85,25.9,27.0,29.55,32.2,33.95,34.95,38.9,18.75,44.75]: add(fx,P(v),pop(),.35)
for i in range(8): add(fx,P(41.0+i*.22),pop(700,1300,.07),.22)
for v in [3.3,5.75,37.6,46.25]: add(fx,P(v),whoosh(),.18)
for v in [6.05,11.95,16.9]: add(fx,P(v),thud(),.6)
for v in [8.1,18.3,22.2,47.65]: add(fx,P(v),ding(),.22)
add(fx,P(49.9),ding(990,1.2),.2)
for i in range(7): add(fx,P(45.2+i*.13),click(),.25)
for i in range(20): add(fx,P(10.5+i*0.065),click(),.12*(1-i/25))
# music: soft pad + pluck, C-Am-F-G, 100bpm
bpm=100;beat=60/bpm;bar=4*beat
chords=[[261.6,329.6,392.0,493.9],[220.0,261.6,329.6,392.0],[174.6,220.0,261.6,329.6],[196.0,246.9,293.7,392.0]]
t=np.arange(N)/SR
for k in range(int(T/bar)+1):
    c=chords[k%4];s=int(k*bar*SR);e=min(N,int((k+1)*bar*SR)+int(0.3*SR))
    if s>=N:break
    tt=np.arange(e-s)/SR
    pad=sum(np.sin(2*np.pi*f/2*tt)+.3*np.sin(2*np.pi*f*tt) for f in c)/len(c)
    a=np.minimum(1,tt/0.4)*np.minimum(1,(bar+0.3-tt)/0.4).clip(0,1)
    mus[s:e]+=pad*a*.35
    for b in range(8):
        f=c[[0,2,1,3,2,1,3,2][b]]*2
        add(mus,k*bar+b*beat/2,np.sin(2*np.pi*f*np.arange(int(.35*SR))/SR)*env(int(.35*SR),0.003,0.09),.22)
    add(mus,k*bar,thud(.18),.35); add(mus,k*bar+2*beat,thud(.18),.25)
fade=np.ones(N);fo=int(1.5*SR);fade[-fo:]=np.linspace(1,0,fo);fade[:int(.3*SR)]=np.linspace(0,1,int(.3*SR))
mus*=fade*0.55
for name,buf in [('music.wav',mus),('fx.wav',fx)]:
    x=np.clip(buf/ max(1,np.abs(buf).max()) * (0.9 if name=='fx.wav' else 0.7),-1,1)
    w=wave.open(name,'w');w.setnchannels(1);w.setsampwidth(2);w.setframerate(SR);w.writeframes((x*32767).astype(np.int16).tobytes());w.close()
print('ok')
