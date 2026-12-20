import numpy as np,json,os
from PIL import Image,ImageFilter
from rembg import remove,new_session
from scipy import ndimage
s=new_session('isnet-general-use')
exec(open('cutp.py').read().split("def rb")[0].split("s=new_session")[1].split('\n',1)[1])  # loads R
BX=json.load(open('boxes.json'))
os.makedirs('lay',exist_ok=True);info={}
def rb(im):return np.array(remove(im,session=s,only_mask=True))
for n,v in R.items():
    im=Image.open(f'src/{n}.jpg').convert('RGB');W,H=im.size
    x0,y0,x1,y1=v[0];m=rb(im.crop(v[0]));b=m>100;lab,k=ndimage.label(b)
    sz=ndimage.sum(b,lab,range(1,k+1));keep=ndimage.binary_fill_holes(lab==1+int(np.argmax(sz)))
    keep=ndimage.binary_dilation(keep,iterations=1)
    A=(m*keep).astype(np.uint8);A[ndimage.binary_erosion(keep,iterations=2)]=255
    cnt=(A>128).sum(1);cap=int(np.argmax(cnt>70))
    cols=np.where(A[cap+6]>128)[0];capw=cols.max()-cols.min();capc=(cols.max()+cols.min())/2
    full=np.zeros((H,W),np.uint8);full[y0:y1,x0:x1]=A
    o=im.convert('RGBA');o.putalpha(Image.fromarray(full));bb=o.getbbox();o.crop(bb).save(f'lay/{n}_bottle.png')
    info[n]={'bottle':list(bb),'cap':[int(capc+x0),cap+y0,int(capw)]}
    L,T,Rr,B=BX[n];bm=Image.new('L',(W,H),0)
    from PIL import ImageDraw;ImageDraw.Draw(bm).rectangle([L,T,Rr,B],fill=255)
    o=im.convert('RGBA');o.putalpha(bm.filter(ImageFilter.GaussianBlur(0.7)));o.crop((L-2,T-2,Rr+3,B+3)).save(f'lay/{n}_box.png')
    info[n]['box']=[L-2,T-2,Rr+3,B+3]
    if len(v)>2 and v[2]:
        x0,y0,x1,y1=v[2];m=rb(im.crop(v[2]));m=m*(m>60);o=im.crop(v[2]).convert('RGBA');o.putalpha(Image.fromarray(m.astype(np.uint8)))
        bb=o.getbbox();o.crop(bb).save(f'lay/{n}_sticks.png');info[n]['sticks']=[bb[0]+x0,bb[1]+y0,bb[2]+x0,bb[3]+y0]
    print(n,info[n])
json.dump(info,open('lay/info.json','w'),indent=1)
