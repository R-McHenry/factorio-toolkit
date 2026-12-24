"""whynot.py OLDPLAN MIN: why no checkpoint of the play of OLDPLAN about minute MIN fits ts.plan: the first started statements that differ"""
import sys,os
from fk.planner import checkpoints as C, plan as P
old=P.parse(open(sys.argv[1],encoding='utf-8').read()); new=P.parse(open('ts.plan',encoding='utf-8').read()); m=float(sys.argv[2]); d='C:/fk/.game/tern/checkpoints'
best=None; k0={}
for tick,start,key,path in C._newest_first(d):
    if tick>m*3600+start: continue
    try: e=list(C._entries(path))
    except Exception: continue
    if C._key(old,e,'.',k0)==key: best=(tick,path,e); break
if not best: print('no checkpoint of the old plan there'); sys.exit()
FIT=0
print('checkpoint',round(best[0]/3600,1),os.path.basename(best[1])); n=0
for place,started,acted in sorted(best[2],key=lambda q:q[0]):
    if started:
        a,b=C._parts(old,place,acted,'.'),C._parts(new,place,acted,'.')
        if a!=b: print(place,a[0][:170],'\n    ->',b[0][:170]); n+=1
    if n>5: break
if not n: print('fits')
sys.exit(1 if n else 0)
