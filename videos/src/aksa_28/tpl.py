import numpy as np,json
from PIL import Image
from scipy import ndimage
I=json.load(open('lay/info.json'))
def prof(n):
    a=np.array(Image.open(f'lay/{n}_b.png'));m=a[:,:,3]>128;H,W=m.shape;cnt=m.sum(1);mx=cnt.max()
    cap=int(np.argmax(cnt>0.3*mx))
    lo=[(np.where(r)[0].min()+np.where(r)[0].max())/2 for r in m[int(cap+(H-cap)*.5):int(cap+(H-cap)*.9)] if r.any()]
    c=np.median(lo);hw=np.array([ (np.where(m[y])[0].max()-np.where(m[y])[0].min())/2 if m[y].any() else 0 for y in range(cap,H)])
    return a,m,cap,c,hw
_,_,_,_,thw=prof('pineapple');thw=ndimage.median_filter(thw,9);tn=thw/np.median(thw[int(len(thw)*.6):int(len(thw)*.9)])
src={'citrus':'citrus','caramel':'caramel'}
for n in src:
    a,m,cap,c,hw=prof(n);H,W=m.shape;L=H-cap
    mh=np.median(hw[int(L*.6):int(L*.9)])
    t=np.interp(np.linspace(0,1,L),np.linspace(0,1,len(tn)),tn)*mh
    # original photo pixels for re-fill
    ob=I[n]['bottle'];ph=np.array(Image.open(f'src/{n}.jpg').convert('RGB'))[ob[1]:ob[3],ob[0]:ob[2]]
    xs=np.arange(W);A=a[:,:,3]
    for i,y in enumerate(range(cap,H)):
        ins=np.abs(xs-c)<=t[i];A[y,~ins]=0;A[y,ins]=255;a[y,ins,:3]=ph[y,ins]
    a[:,:,3]=A;Image.fromarray(a).save(f'lay/{n}_b.png');print(n,mh)
