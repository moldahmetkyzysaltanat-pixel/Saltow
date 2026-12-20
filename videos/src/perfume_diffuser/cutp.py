import numpy as np,os
from PIL import Image,ImageFilter
from rembg import remove,new_session
from scipy import ndimage
from scipy.spatial import ConvexHull
from PIL import ImageDraw
s=new_session('isnet-general-use')
R={ # bottle rect, box rect, extra rect
'afgan':((60,170,448,1150),(448,185,752,1100),None),
'aventa':((110,540,420,1080),(405,205,670,1065),(668,245,815,1015)),
'ganymed':((110,170,451,1130),(445,185,715,1115)),
'lastcherry':((130,570,418,1060),(405,335,620,1000)),
'molecule':((80,240,475,1110),(458,255,705,1058)),
'narkotiq':((140,250,464,1110),(458,270,718,1068)),
'opium':((215,575,494,1040),(476,235,732,968)),
'savage':((120,200,458,1060),(452,330,676,1008)),
'vanilla':((120,180,458,1140),(450,200,740,1100)),
}
import json
BX=json.load(open('boxes.json'))
def rb(im):return np.array(remove(im,session=s,only_mask=True))
os.makedirs('cut2',exist_ok=True)
for n,v in R.items():
    im=Image.open(f'src/{n}.jpg').convert('RGB');W,H=im.size
    A=np.zeros((H,W),np.uint8)
    # bottle
    x0,y0,x1,y1=v[0];m=rb(im.crop(v[0]))
    b=m>100;lab,k=ndimage.label(b)
    if k:
        sz=ndimage.sum(b,lab,range(1,k+1));keep=lab==1+int(np.argmax(sz))
        keep=ndimage.binary_fill_holes(keep);keep=ndimage.binary_dilation(keep,iterations=1)
        A[y0:y1,x0:x1]=np.maximum(A[y0:y1,x0:x1],(m*keep).astype(np.uint8))
        # solid body: fill interior fully
        A[y0:y1,x0:x1][ndimage.binary_erosion(keep,iterations=2)]=255
    L,T,Rr,B=BX[n];pm=Image.new('L',(W,H),0);ImageDraw.Draw(pm).rectangle([L,T,Rr,B],fill=255)
    A=np.maximum(A,np.array(pm.filter(ImageFilter.GaussianBlur(0.7))))
    if len(v)>2 and v[2]:
        x0,y0,x1,y1=v[2];m=rb(im.crop(v[2]));A[y0:y1,x0:x1]=np.maximum(A[y0:y1,x0:x1],m*(m>60))
    o=im.convert('RGBA');o.putalpha(Image.fromarray(A));o=o.crop(o.getbbox());o.save(f'cut2/{n}.png');print(n,o.size)
