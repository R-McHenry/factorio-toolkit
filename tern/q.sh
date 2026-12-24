#!/bin/bash
# q.sh T0 T1: the play so far, a line a minute, the techs, the sites and what was refused
tail -1 ts.txt | cut -c1-50;  python mk2.py /c/fk/.game/tern/plays/ts.jsonl $1 $2 iron-plate,copper-plate,steel-plate,electronic-circuit,transport-belt,inserter,electric-mining-drill,automation-science-pack,logistic-science-pack,lab,iron-gear-wheel,pipe,pipe-to-ground,assembling-machine-2,pumpjack,gun-turret,underground-belt,chemical-plant,oil-refinery,firearm-magazine,military-science-pack,${3:-plastic-bar}
python - $1 $2 <<'P'
import json,sys
a,b=int(sys.argv[1]),int(sys.argv[2])
for l in open('C:/fk/.game/tern/plays/ts.jsonl'):
    r=json.loads(l)
    if r.get('row')=='action' and a*3600<=r['started']<=b*3600:
        ch=r.get('changed') or {}
        w=r['words']
        if 'paste out/' in w and any(x in w for x in ('out/b_','out/wfe','out/efe','out/ncu','out/mines','out/ew','out/pw','out/d2')): print('%.1f%s'%(r['started']/3600,'' if r.get('built') is None else '-%.1f'%(r['built']/3600)),w.split('out/')[1].split('.')[0],end='; ')
print()
for l in open('C:/fk/.game/tern/plays/ts.jsonl'):
    r=json.loads(l)
    if r.get('row')=='action' and a*3600<=r['started']<=b*3600:
        for f in (r.get('changed') or {}).get('findings') or []:
            if 'research' not in f['code'] and '@4,33' not in r['words']: print('%.1f'%(r['started']/3600),r['words'][:70],'|',f['code'],f['msg'][:110],f.get('where'))
P
python techs.py | tail -1 | tr ';' '\n' | tail -${4:-8} | tr '\n' ';'
