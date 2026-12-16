import json,subprocess
S=[(5.38171,6.38454),(9.21252,9.78546),(13.9826,14.321),(25.157,26.0395),(31.9717,32.5886),(34.8303,35.7407),(37.5747,39.0891),(43.3158,44.193),(45.3694,46.9637)]
keep=[];a=0.62
for s,e in S:
    keep.append((a,s+0.13)); a=e-0.09
keep.append((a,53.2))
# map old->new
segs=[];n=0
for a,b in keep: segs.append([a,b,n]); n+=b-a
print(round(n,3)); json.dump(segs,open('cuts.json','w'))
sel='+'.join(f'between(t,{a:.3f},{b:.3f})' for a,b in keep)
subprocess.run(['ffmpeg','-v','error','-y','-i','clean.wav','-af',f"aselect='{sel}',asetpts=N/SR/TB",'voice.wav'],check=True)
w=json.load(open('w.json'))
def m(t):
    for a,b,o in segs:
        if t<b: return round(o+max(0,t-a),2)
    return round(n,2)
print(' '.join(f'{m(a)}|{t.strip()}' for a,b,t in w))
