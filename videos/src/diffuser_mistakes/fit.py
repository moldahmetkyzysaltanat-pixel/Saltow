import numpy as np,os,sys
from PIL import Image,ImageFilter
from rembg import remove,new_session
from scipy import ndimage
U='/root/.claude/uploads/ef06bc49-e802-5b17-9e91-d69bba1f9531'
L=[("01_nectarine","083aaee7",(150,335,425,1105)),("02_strawberry","283dbf9d",(160,305,420,1088)),("03_jcherry","44f69e33",(180,320,448,1092)),("04_citrus","af343002",(180,305,458,1092)),("05_wildberries","fb78e8b4",(162,305,422,1082)),("06_bubblegum","391665b6",(438,330,705,975)),("07_spring","25a9d9df",(130,310,452,1048)),("08_candy","fa5f842c",(180,290,470,1042)),("09_lavender","51dd1749",(196,295,442,998)),("10_coconut","f96774b6",(205,225,472,1002)),("11_chocolate","546da4c3",(198,285,468,1002)),("12_sandalwood","dcadb9b4",(168,310,448,1112)),("13_powder","88b18764",(152,325,448,1088)),("14_whitesoap","12c65d3e",(148,340,442,1088)),("15_flowergarden","6fd8129a",(172,265,442,1052)),("16_melon","55108eb5",(168,250,475,1080)),("17_pineapple","f785136d",(212,222,445,1018))]
P=18
sess=new_session('isnet-general-use')
def rb(im):
    return np.array(remove(im,session=sess,post_process_mask=True))[:,:,3]
def bottle_from(alpha):
    m=alpha>128;H,W=m.shape;w=m.sum(1)
    mx=w.max();cap=int(np.argmax(w>0.33*mx))  # first wide row = cap top
    bot=np.where(w>0.2*mx)[0].max()
    sub=m[cap:bot+1].copy()
    # center from lower body
    lo=sub[int(len(sub)*0.55):int(len(sub)*0.9)]
    cs=[(np.where(r)[0].min()+np.where(r)[0].max())/2 for r in lo if r.any()]
    c=np.median(cs)
    out=np.zeros_like(sub)
    xs=np.arange(W)
    hw=[]
    for y,r in enumerate(sub):
        if r.any():
            l,rr=np.where(r)[0].min(),np.where(r)[0].max();hw.append(min(c-l,rr-c))
        else: hw.append(0)
    hw=ndimage.median_filter(np.array(hw,float),size=9)
    for y in range(len(sub)): out[y]=np.abs(xs-c)<=hw[y]
    return out,cap,bot,c
# template from lavender & melon (clean dark bottles)
def load_alpha(name,box):
    im=Image.open(f"{U}/{dict((n,f) for n,f,_ in L)[name]}-image.jpg").convert('RGB')
    x0,y0,x1,y1=box;im=im.crop((x0-P,y0-P,x1+P,y1+P));return im,rb(im)
_,la=load_alpha('09_lavender',dict((n,b) for n,_,b in L)['09_lavender'])
T,tc,tb,tcx=bottle_from(la)
T=ndimage.binary_fill_holes(T)
th,tw=T.shape
print('template',th,tw,tc,tb,tcx)
os.makedirs('fix',exist_ok=True)
def place(s,ry,cx,top,shape):
    H,W=shape;h=int(th*s*ry);w=int(tw*s)
    t=np.array(Image.fromarray((T*255).astype(np.uint8)).resize((w,h),Image.BILINEAR))>127
    M=np.zeros(shape,bool);x0=int(round(cx-tcx*s));y0=int(round(top))
    ys,xs=max(0,y0),max(0,x0);ye,xe=min(H,y0+h),min(W,x0+w)
    if ye<=ys or xe<=xs: return M
    M[ys:ye,xs:xe]=t[ys-y0:ye-y0,xs-x0:xe-x0];return M
for n,f,box in L:
    im,al=load_alpha(n,box);H,W=al.shape
    A=al>128
    tgt,cap,bot,c=bottle_from(al)
    tgtfull=np.zeros_like(A);tgtfull[cap:bot+1]=tgt
    best=None
    s0=(bot-cap)/(tb-tc)
    for s in np.linspace(s0*0.85,s0*1.12,14):
        for ry in (0.94,0.97,1.0,1.03,1.06):
            for dy in range(-30,31,3):
                M=place(s,ry,c,cap+dy,A.shape)
                # IoU with rembg alpha below template top
                inter=(M&A).sum();uni=(M|(A&(np.arange(H)[:,None]>=cap+dy))).sum()
                sc=inter/max(uni,1)
                if best is None or sc>best[0]: best=(sc,s,ry,dy)
    sc,s,ry,dy=best
    M=place(s,ry,c,cap+dy,A.shape)
    Mi=Image.fromarray((M*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.1))
    top=cap+dy
    a=al.copy();a[top+int(0.02*H):]=0   # sticks only above cap
    # keep sticks: largest components touching cap area
    final=np.maximum(a,np.array(Mi))
    o=im.convert('RGBA');o.putalpha(Image.fromarray(final.astype(np.uint8)))
    o=o.crop(o.getbbox());o.save(f'fix/{n}.png');print(n,'iou %.3f s %.3f ry %.2f dy %d'%(sc,s,ry,dy),o.size)
