import numpy as np, json
sr=48000; a=np.fromfile('vo48.raw',dtype=np.float32)
cuts=[(0,0.98),(3.70,3.98),(13.68,13.98),(14.60,14.94),(16.92,17.64),(18.52,18.88),(22.98,23.34),(24.20,24.56),(26.02,26.56),(31.12,32.72)]
end=35.0; keep=[]; p=0
for s,e in cuts:
    if s>p: keep.append((p,s))
    p=e
keep.append((p,end)); json.dump(keep,open('keep.json','w'))
xf=int(0.012*sr); out=np.zeros(0,np.float32)
for s,e in keep:
    seg=a[int(s*sr):int(e*sr)].copy()
    if len(out):
        r=np.linspace(0,1,xf,dtype=np.float32); out[-xf:]=out[-xf:]*(1-r)+seg[:xf]*r; seg=seg[xf:]
    out=np.concatenate([out,seg])
fo=int(0.03*sr); out[-fo:]*=np.linspace(1,0,fo); out[:int(0.005*sr)]*=np.linspace(0,1,int(0.005*sr))
out.tofile('vo_cut.raw'); print(len(out)/sr)
