import json,sys
for l in open(r'C:\fk\.game\tern-bench\plays\%s.jsonl'%sys.argv[1],encoding='utf-8'):
    try: r=json.loads(l)
    except ValueError: continue
    c=r.get('changed') or {}
    if r.get('words'): print(r['words'][:70],'|',str(c.get('lines'))[:330],'|',[f.get('msg','')[:200] for f in c.get('findings') or []])
