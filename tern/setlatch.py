"""setlatch.py "WORDS OF THE FIRST WAIT"=MIN ...: a block's minute, found by its first wait (then make_plan.py again)"""
import json,sys,latch
D=json.load(open('latch.json')); L,B=latch.blocks(open('tern.plan').read()); keys=set()
for b in B:
    if latch.clock(L,b): continue
    k=latch.key(L,b); keys.add(k)
    for a in sys.argv[1:]:
        w,m=a.rsplit('=',1)
        if L[b[0]].strip().endswith(w) or L[b[0]+1].strip().endswith(w): D[k]=int(m); print(m,w,'|',k[:80])
json.dump({k:v for k,v in D.items() if k in keys},open('latch.json','w'),indent=0)
