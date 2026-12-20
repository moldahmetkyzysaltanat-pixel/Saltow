import json,numpy as np
from PIL import Image
I=json.load(open('lay/info.json'))
src='narkotiq';S=Image.open(f'lay/{src}_bottle.png');sb=I[src]['bottle'];sc=I[src]['cap']
cut=sc[1]-sb[1]+4
st=S.crop((0,0,S.width,cut));a=np.array(st)
cx=sc[0]-sb[0]
for t in ['opium','lastcherry']:
    B=Image.open(f'lay/{t}_bottle.png');bb=I[t]['bottle'];c=I[t]['cap']
    k=c[2]/sc[2];s2=st.resize((int(st.width*k),int(st.height*k)),Image.LANCZOS)
    tcx=c[0]-bb[0];tcy=c[1]-bb[1]
    ox=int(tcx-cx*k);oy=int(tcy+6-s2.height)
    pad_top=max(0,-oy);padl=max(0,-ox);padr=max(0,ox+s2.width-B.width)
    C=Image.new('RGBA',(B.width+padl+padr,B.height+pad_top),(0,0,0,0))
    C.alpha_composite(s2,(ox+padl,oy+pad_top));C.alpha_composite(B,(padl,pad_top))
    C.save(f'lay/{t}_bottle.png')
    I[t]['bottle']=[bb[0]-padl,bb[1]-pad_top,bb[2]+padr,bb[3]];print(t,C.size,I[t]['bottle'])
json.dump(I,open('lay/info.json','w'),indent=1)
