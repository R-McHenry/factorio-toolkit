"""names.py [FILE] [FROM_MIN]: each named paste of the play: ordered, stood, minutes between"""
import json,sys
f=sys.argv[1] if len(sys.argv)>1 else 'C:/fk/.game/tern/plays/ts.jsonl'; a=float(sys.argv[2]) if len(sys.argv)>2 else 0
R={}
for l in open(f):
    r=json.loads(l)
    if r.get('row')=='action' and r.get('name') and 'nil.fkp' not in r['words']:
        b=r.get('built'); R[r['name']]=(r['started']/3600,b/3600 if b else None,r['words'][:46])
o=[]
for n,(s,b,w) in sorted(R.items(),key=lambda q:q[1][0]):
    if s>=a: o.append(f"{n:10s} {s:5.1f} -> {b and '%5.1f'%b or '  -  '}")
k=(len(o)+3)//4
for i in range(k): print('   '.join(o[j*k+i] if j*k+i<len(o) else '' for j in range(4)))
