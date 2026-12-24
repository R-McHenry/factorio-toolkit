"""cmpr.py A.jsonl B.jsonl [T0 T1]: two plays side by side, a line a minute"""
import json,sys
def load(f):
    d={}
    for l in open(f):
        r=json.loads(l)
        if r.get('row')=='interval':
            t=int(r['tick'])/3600
            if abs(t-round(t))<.02: d[round(t)]=r
    return d
K=(('dr','electric-mining-drill'),('belt','transport-belt'),('ins','inserter'),('ec','electronic-circuit'),('Fe','iron-plate'),('Cu','copper-plate'),('red','automation-science-pack'),('grn','logistic-science-pack'),('lab','lab'),('ptg','pipe-to-ground'),('mil','military-science-pack'),('mine','land-mine'),('blu','chemical-science-pack'))
a,b=load(sys.argv[1]),load(sys.argv[2]); t0,t1=(int(x) for x in (sys.argv[3:5] or (18,60)))
for t in range(t0,t1+1):
    o=[]
    for s,k in K:
        x=a[t]['made'].get(k,0) if t in a else '-'; y=b[t]['made'].get(k,0) if t in b else '-'
        if x or y: o.append(f'{s} {x}/{y}')
    g=lambda d: sum(d[t]['ghosts'].values()) if t in d else '-'
    if t in a or t in b: print(t,' '.join(o),'gh',g(a),'/',g(b))
