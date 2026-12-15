import json
m=json.load(open('map.json'))
S=0.94
tpl=open('tpl.html').read()
tpl=tpl.replace('__D__',m['d']).replace('__S__',str(S)).replace('__C__',json.dumps(m['cities'],ensure_ascii=False))
tpl=tpl.replace('__W__',str(round(m['w']*S,1))).replace('__H__',str(round(m['h']*S,1)))
open('overlay.html','w').write(tpl)
