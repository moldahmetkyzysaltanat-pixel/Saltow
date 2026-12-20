import json,subprocess
S=[(5.54285,5.88494),(6.53661,6.96593),(17.0927,17.6332),(18.5749,19.742),(35.2453,36.4282),(38.9337,39.5148),(40.1241,41.5471),(45.4414,45.7317),(48.4642,49.1046),(49.7586,50.1808),(52.6251,53.0869),(57.5117,58.0476)]
keep=[];a=0.0
for s,e in S:
    if e-s>0.3: keep.append((a,s+0.12)); a=e-0.09
keep.append((a,60.9))
segs=[];n=0
for a,b in keep: segs.append([a,b,n]); n+=b-a
print(round(n,3));json.dump(segs,open('cuts.json','w'))
sel='+'.join(f'between(t,{a:.3f},{b:.3f})' for a,b in keep)
subprocess.run(['ffmpeg','-v','error','-y','-i','clean.wav','-af',f"aselect='{sel}',asetpts=N/SR/TB,afade=t=in:d=0.02",'voice.wav'],check=True)
w=json.load(open('w.json'))
def m(t):
    for a,b,o in segs:
        if t<b: return round(o+max(0,t-a),2)
    return round(n,2)
print(' '.join(f'{m(a)}|{t.strip()}' for a,b,t in w))
