import json,subprocess
S=[(6.216,7.14625),(7.84804,8.14537),(10.1449,10.8227),(17.0455,17.4415),(18.7335,19.0661),(19.2741,19.5777),(20.8567,21.1809),(25.4452,25.7919),(28.1758,28.5497),(29.8765,30.3132),(38.2264,38.5561),(43.5233,43.9072),(49.1741,50.0813)]
keep=[];a=1.22
for s,e in S:
    if e-s>0.3: keep.append((a,s+0.11)); a=e-0.09
keep.append((a,52.45))
segs=[];n=0
for a,b in keep: segs.append([a,b,n]); n+=b-a
print(round(n,3));json.dump(segs,open('cuts.json','w'))
sel='+'.join(f'between(t,{a:.3f},{b:.3f})' for a,b in keep)
subprocess.run(['ffmpeg','-v','error','-y','-i','clean.wav','-af',f"aselect='{sel}',asetpts=N/SR/TB,afade=t=in:d=0.03",'voice.wav'],check=True)
w=json.load(open('w.json'))
def m(t):
    for a,b,o in segs:
        if t<b: return round(o+max(0,t-a),2)
    return round(n,2)
print(' '.join(f'{m(a)}|{t.strip()}' for a,b,t in w))
