import numpy as np,json
from PIL import Image,ImageDraw
bx=json.load(open('boxes2.json'))
E={'almond':(236,1090),'bergamot':(226,1114),'bubblegum':(230,1114),'candy':(280,1034),'caramel':(234,1104),'chocolate':(264,1104),'cinnamon':(280,1104),'citrus':(268,1104),'coconut':(274,1134),'coffee':(274,1165),'flowergarden':(226,1076),'honeysuckle':(326,1144),'japcherry':(284,1136),'jasmine':(204,1120),'linden':(240,1080),'mango':(220,1096),'peach':(260,1000),'pineapple':(250,1054),'powder':(344,1086),'sandalwood':(256,1050),'seaweed':(250,1036),'spring':(216,942),'strawberry':(220,1096),'vanilla':(216,1144),'violet':(284,1076),'whitelily':(310,1040),'whitesoap':(250,1130),'wildberries':(324,1160)}
out={};tiles=[]
for n,(t0,b0) in E.items():
    L,_,R,_=bx[n];g=np.array(Image.open(f'src/{n}.jpg').convert('L'),float)[:,L+8:R-8].mean(1)
    def ref(c,sign):
        best=None
        for y in range(max(8,c-25),min(1192,c+26)):
            d=(g[y-6:y].mean()-g[y:y+6].mean())*sign
            if best is None or d>best[0]:best=(d,y)
        return best[1]
    T=ref(t0,1);B=ref(b0,-1)
    out[n]=[L,T,R,B];print(n,(t0,b0),(T,B))
    im=Image.open(f'src/{n}.jpg').convert('RGB');d=ImageDraw.Draw(im);d.rectangle(out[n],outline=(0,255,0),width=3)
    tiles.append(im.crop((L-40,T-40,R+40,T+60)).resize(((R-L+80),100)));tiles.append(im.crop((L-40,B-60,R+40,B+40)).resize(((R-L+80),100)))
json.dump(out,open('boxes3.json','w'))
S=Image.new('RGB',(300*8,110*7),'white')
for i,t in enumerate(tiles):S.paste(t.resize((290,100)),((i%8)*300,(i//8)*110))
S.save('tbchk.jpg')
