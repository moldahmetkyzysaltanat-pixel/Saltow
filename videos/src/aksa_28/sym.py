import numpy as np,json,glob
from PIL import Image
from scipy import ndimage
I=json.load(open('lay/info.json'))
for n in I:
    im=Image.open(f'lay/{n}_b.png');a=np.array(im);A=a[:,:,3]
    m=A>128;H,W=m.shape;cnt=m.sum(1);mx=cnt.max()
    cap=int(np.argmax(cnt>0.3*mx))
    lo=[(np.where(r)[0].min()+np.where(r)[0].max())/2 for r in m[int(cap+(H-cap)*.5):int(cap+(H-cap)*.9)] if r.any()]
    c=np.median(lo);xs=np.arange(W)
    hw=np.zeros(H)
    for y in range(cap,H):
        r=np.where(m[y])[0]
        if len(r): hw[y]=min(c-r.min(),r.max()-c)
    hw[cap:]=ndimage.median_filter(hw[cap:],size=9)
    for y in range(cap,H):
        out=np.abs(xs-c)>hw[y]+1.5
        A[y,out]=0
        A[y,~out&(np.abs(xs-c)<hw[y]-1.5)]=np.maximum(A[y,~out&(np.abs(xs-c)<hw[y]-1.5)],255) if hw[y]>5 else A[y,~out&(np.abs(xs-c)<hw[y]-1.5)]
    a[:,:,3]=A;o=Image.fromarray(a);bb=o.getbbox()
    o.crop(bb).save(f'lay/{n}_b.png')
    ob=I[n]['bottle'];I[n]['bottle']=[ob[0]+bb[0],ob[1]+bb[1],ob[0]+bb[2],ob[1]+bb[3]]
json.dump(I,open('lay/info.json','w'))
