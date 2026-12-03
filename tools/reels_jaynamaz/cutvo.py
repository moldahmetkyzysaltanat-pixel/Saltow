import numpy as np, json
sr=48000; a=np.fromfile('build/vo48.raw',dtype=np.float32)
cuts=[(3.17,3.40),(8.03,8.77),(11.55,11.97),(17.54,18.16),(21.66,21.82)]
end=24.95; keep=[]; p=0
for s,e in cuts: keep.append((p,s)); p=e
keep.append((p,end))
json.dump(keep,open('build/keep.json','w'))
xf=int(0.012*sr); out=np.zeros(0,np.float32)
for s,e in keep:
  seg=a[int(s*sr):int(e*sr)].copy()
  if len(out):
    r=np.linspace(0,1,xf,dtype=np.float32); out[-xf:]=out[-xf:]*(1-r)+seg[:xf]*r; seg=seg[xf:]
  out=np.concatenate([out,seg])
fo=int(0.03*sr); out[-fo:]*=np.linspace(1,0,fo)
out.tofile('build/vo_cut.raw'); print(len(out)/sr)
