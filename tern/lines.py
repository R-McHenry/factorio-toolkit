import json,sys
for l in open(sys.argv[1]):
    r=json.loads(l)
    c=r.get('changed')
    if r.get('row')=='action' and c and isinstance(c,dict) and c.get('lines') and (len(sys.argv)<3 or sys.argv[2] in r['words']): print(c['lines'][0][:230])
