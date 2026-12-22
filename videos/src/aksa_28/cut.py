import numpy as np,json,os
from PIL import Image,ImageDraw,ImageFilter
from rembg import remove,new_session
from scipy import ndimage
s=new_session('isnet-general-use');BX=json.load(open('boxes3.json'));os.makedirs('lay',exist_ok=True);info={}
for n,(L,T,R,B) in BX.items():
    im=Image.open(f'src/{n}.jpg').convert('RGB');W,H=im.size
    right=(L+R)/2<448
    x0,x1=(R+4,min(W,R+380)) if right else (max(0,L-380),L-4)
    y0,y1=130,min(H,B+60)
    m=np.array(remove(im.crop((x0,y0,x1,y1)),session=s,only_mask=True))
    m[B+6-y0:]=0
    bm=m>100;lab,k=ndimage.label(bm);sz=ndimage.sum(bm,lab,range(1,k+1));keep=lab==1+int(np.argmax(sz))
    keep=ndimage.binary_fill_holes(keep);keep=ndimage.binary_dilation(keep,iterations=1)
    A=(m*keep).astype(np.uint8);A[ndimage.binary_erosion(keep,iterations=2)]=255
    full=np.zeros((H,W),np.uint8);full[y0:y1,x0:x1]=A
    o=im.convert('RGBA');o.putalpha(Image.fromarray(full));bb=o.getbbox();o.crop(bb).save(f'lay/{n}_b.png')
    bxm=Image.new('L',(W,H),0);ImageDraw.Draw(bxm).rectangle([L,T,R,B],fill=255)
    o2=im.convert('RGBA');o2.putalpha(bxm.filter(ImageFilter.GaussianBlur(.7)));o2.crop((L-2,T-2,R+3,B+3)).save(f'lay/{n}_x.png')
    info[n]={'bottle':list(bb),'box':[L-2,T-2,R+3,B+3],'right':bool(right),'clip':[x0,y0,x1,y1]}
    print(n,info[n])
json.dump(info,open('lay/info.json','w'))
