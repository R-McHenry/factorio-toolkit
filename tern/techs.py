"""when each technology was in, from the capital rows of plays/ts.jsonl (and run.jsonl before them)"""
import json,sys
seen={}
for f in sys.argv[1:] or ['C:/fk/.game/tern/plays/ts.jsonl']:
    for l in open(f):
        r=json.loads(l)
        if r.get('row')=='capital':
            for t in r['research']['researched']:
                seen.setdefault(t,int(r['tick']))
o=sorted(seen.items(),key=lambda x:x[1]); print('; '.join(f'{t//3600}:{t%3600//60:02d} {n}' for n,t in o))
