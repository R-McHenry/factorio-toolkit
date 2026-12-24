"""stk.py A B STEP [FILE] ITEM...: made / in stock of each item, every STEP minutes"""
import json,sys
a=sys.argv[1:]; A,B,S=map(int,a[:3]); a=a[3:]
f='C:/fk/.game/tern/plays/'+(a.pop(0) if a[0].endswith('.jsonl') else 'ts.jsonl')
print('min '+' '.join(k[-11:].rjust(12) for k in a))
for l in open(f):
    if '"interval"' not in l: continue
    r=json.loads(l)
    if r.get('row')=='interval' and r['tick']%(3600*S)==0 and A*3600<=r['tick']<=B*3600:
        print(str(r['tick']//3600).rjust(3)+' '+' '.join(f"{r['made'].get(k,0)}/{r['stock'].get(k,0)}".rjust(12) for k in a))
