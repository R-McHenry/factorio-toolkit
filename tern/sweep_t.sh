python -u play_b.py ${2:-sweep}.plan --fresh 2>&1 | grep -v "game --file foes" | cut -c1-200 | tail -${1:-20}
SW=${2:-sweep} python - <<'P'
import json,os,re
for l in open(r'C:\fk\.game\tern-bench\plays\%s.jsonl'%os.environ['SW'],encoding='utf-8'):
    try: r=json.loads(l)
    except ValueError: continue
    if 'foes.lua' in r.get('words',''):
        c=(r.get('changed') or {}).get('lines',['?'])[0]
        c=re.sub(r'\["acid[^}]*?\] = \d+,? ?','',c); c=c.replace('["','').replace('"]','').replace('spawner','sp').replace('small-','').replace('turret','t'); print(c[:260])
P
