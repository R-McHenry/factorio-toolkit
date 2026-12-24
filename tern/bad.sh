#!/bin/bash
# bad.sh: findings of the current play's record that its printout leaves out (refused pastes and the like)
export PYTHONPATH='C:\fk'; python - <<'P'
import json
for l in open(r'C:\fk\.game\tern\plays\ts.jsonl',encoding='utf-8'):
    try: r=json.loads(l)
    except ValueError: continue
    c=r.get('changed') or {}
    if not isinstance(c,dict): continue
    for f in c.get('findings',[]):
        if not f.get('warning') and f['code']!='research-refused': t=r.get('done') or 0; print('%dm%02ds'%(t//3600,t%3600//60),r.get('words','')[:60],'|',f['code'],f['msg'][:230])
P
