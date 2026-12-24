import json,sys
for l in open(sys.argv[1],encoding='utf-8'):
    r=json.loads(l)
    if r.get('row')=='action': print(r['done'],r['words'][:60],'\n'.join((r.get('changed') or {}).get('lines') or [str(r)[:300]])[:900])
