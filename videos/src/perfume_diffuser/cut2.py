import json,subprocess,re
S=[(2.33672,2.49516),(5.53769,5.74644),(6.38233,6.61396),(14.5623,14.8622),(16.7376,16.9505),(17.8818,18.0995),(18.4467,18.7134),(21.8915,22.1099),(23.1172,23.2736),(26.4481,26.6218),(27.6913,27.8239),(28.2123,28.5333),(33.5818,33.815),(36.318,36.5307),(37.1313,37.3456),(41.1868,41.5294),(44.0735,44.4648),(45.0985,45.3279),(47.0164,47.2883),(47.758,47.9788),(51.9715,52.1248),(52.3883,52.6183),(54.6754,54.8162)]
keep=[];a=0.0
for s,e in S: keep.append((a,s+0.05)); a=e-0.04
keep.append((a,55.484))
segs=[];n=0
for a,b in keep: segs.append([round(a,4),round(b,4),round(n,4)]); n+=b-a
print('new dur',round(n,3));json.dump(segs,open('cuts2.json','w'))
sel='+'.join(f'between(t,{a:.4f},{b:.4f})' for a,b in keep)
subprocess.run(['ffmpeg','-v','error','-y','-i','voice.wav','-af',f"aselect='{sel}',asetpts=N/SR/TB",'voice2.wav'],check=True)
