"""rate.py A B STEP item...: made per minute of each item between minutes, from the play's record"""
import json,sys
a,b,st=float(sys.argv[1]),float(sys.argv[2]),float(sys.argv[3]); items=sys.argv[4:]; f='C:/fk/.game/tern/plays/ts.jsonl'
if items and items[0].endswith('.jsonl'): f='C:/fk/.game/tern/plays/'+items.pop(0)
R={}
for l in open(f):
    if '"interval"' not in l: continue
    r=json.loads(l)
    if r.get('row')=='interval': R[round(r['tick']/3600,1)]=r
ks=sorted(R); 
def at(t): return R[min(ks,key=lambda k:abs(k-t))]
print('min   '+' '.join(f'{i[:11]:>11}' for i in items))
t=a
while t<b-1e-6:
    x,y=at(t),at(t+st); d=(y['tick']-x['tick'])/3600 or 1
    print(f'{t:5.0f} '+' '.join(f"{(y['made'].get(i,0)-x['made'].get(i,0))/d:11.1f}" for i in items)); t+=st
