import numpy as np,json
from PIL import Image,ImageDraw
from scipy import ndimage
bx=json.load(open('boxes.json'));out={};tiles=[]
for n,(L,T,R,B) in bx.items():
    a=np.array(Image.open(f'src/{n}.jpg').convert('RGB'),float);g=a.mean(2);sat=a.max(2)-a.min(2)
    dk=(g<75)&(sat<50)
    s1=dk[:,L+4:L+16].mean(1);s2=dk[:,R-15:R-3].mean(1)
    ok=(s1>0.7)&(s2>0.7);ok=ndimage.binary_closing(ok,structure=np.ones(25))
    ys=np.where(ok)[0];runs=np.split(ys,np.where(np.diff(ys)>1)[0]+1);run=max(runs,key=len)
    T,B=int(run[0]),int(run[-1])
    out[n]=[L,T,R,B];print(n,out[n],len(run))
    im=Image.open(f'src/{n}.jpg').convert('RGB');d=ImageDraw.Draw(im);d.rectangle(out[n],outline=(0,255,0),width=4)
    tiles.append(im.resize((256,343)))
json.dump(out,open('boxes2.json','w'))
S=Image.new('RGB',(256*7,343*4))
for i,t in enumerate(tiles):S.paste(t,((i%7)*256,(i//7)*343))
S.save('boxdet.jpg')
