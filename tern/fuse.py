"""fuse.py T0 T1 [plate]: where a plate went between two minutes, from what was made (recipe amounts written here)"""
import json,sys
a,b=int(sys.argv[1]),int(sys.argv[2]); f=sys.argv[3] if len(sys.argv)>3 else 'ts'
R={'iron-gear-wheel':(2,0),'electronic-circuit':(1,0),'steel-plate':(5,0),'transport-belt':(.5,.5),'inserter':(1,1),'pipe':(1,0),'electric-mining-drill':(10,5),'underground-belt':(5,0),'pipe-to-ground':(2.5,0),'firearm-magazine':(4,0),'gun-turret':(20,10),'grenade':(5,0),'iron-stick':(.5,0),'assembling-machine-1':(9,5),'advanced-circuit':(0,0),'splitter':(5,0),'sulfuric-acid':(0,0),'automation-science-pack':(0,1),'engine-unit':(0,1),'lab':(0,10)}
m={}
for l in open(f'C:/fk/.game/tern/plays/{f}.jsonl'):
    r=json.loads(l)
    if r.get('row')=='interval': m[int(r['tick'])]=r['made']
d={k:m[b*3600].get(k,0)-m[a*3600].get(k,0) for k in m[b*3600]}
n=b-a; print('Fe made/min',d['iron-plate']/n,'Cu',d['copper-plate']/n)
for k,(p,g) in R.items():
    if d.get(k): print(f'{k:24} {d[k]/n:7.1f}/min  plates {p*d[k]/n:6.0f}  gears {g*d[k]/n:6.0f}')
