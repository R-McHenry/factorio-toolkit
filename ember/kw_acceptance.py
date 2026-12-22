"""Compare campaign submissions, accepted sites and observed construction.

  python -B kw_acceptance.py kw_cleanhand100 kw_open100 kw_city100

Counts are distinct Nauvis (x,y,prototype) triples. A live survey confirms
one building. FK's built event confirms a stamp. Neither proves throughput.
"""
from pathlib import Path
from functools import lru_cache
from collections import Counter
import json,re
from fk.api import read_layout,read_reading
from kw_window import record
from kw_districts import ZONES,furnace_readings,ordered_sites

@lru_cache(None)
def inherited():
    base=read_reading('history90_layout.json').layout
    return frozenset((*base.xy(e),e.name) for e in base.entities.values())


def sites():
    old=inherited()
    zones={t:k for k,v in ZONES.items() for t in v.split()}
    orders=ordered_sites()
    zones.update({'plant'+z[0].upper()+z[1:]:z for z in ZONES})
    zones.update(dict.fromkeys(('isotopes','cellshop','reactorTools','lakeside','lakePaving'),'nuclear'))
    zones['flightStores']=zones['deckShop']='flight'
    plan=Path('kilnway.plan').read_text()
    result={}
    for tag,stem,i,j,end in re.findall(r'^  (\w+): paste ([\w-]+)\.fkp @(-?\d+),(-?\d+)(.*)$',plan,re.M):
        if 'on platform' in end:continue
        layout=read_layout(stem+'.fkp')
        for e in layout.entities.values():
            x,y=layout.xy(e)
            q=(int(i)+x,int(j)+y,e.name)
            if q in old:continue
            result[q]=zones.get(orders.get(q,tag),'defence' if tag.startswith(('rim','line','inland')) or e.name=='land-mine' else 'other')
    return result

def check(stem,site,report=True,end=None):
    offsets=furnace_readings()
    sent=set()
    accepted=set()
    seen=set()
    finished=set()
    recipes={}
    issues=Counter()
    failures=Counter()
    first=last=None
    for line in record(stem,'.jsonl').open('rb'):
        if not any(k in line for k in (b'"interval"',b'"action"',b'"view"')):continue
        r=json.loads(line)
        t=r.get('tick') or r.get('done')
        if end and t and t>end*3600:continue
        if r.get('row')=='interval':
            last=r
            if first is None:first=r
        if r.get('row')=='action' and r.get('done'):
            c=r.get('changed') or {}
            words=r.get('words','')
            if 'on platform' in words:continue
            for issue in c.get('findings',[]):
                if not issue.get('warning') and not words.startswith(('paste ','wire ')):
                    failures[issue['code'],words]+=1
            if words.startswith(('paste ','wire ')):
                issues.update(f['code'] for f in c.get('findings',[]))
            if not words.startswith('paste '):continue
            def coords(pieces):
                return {(*p,n) for p,n,*_ in pieces if p is not None}
            ok=coords(c.get('pasted') or [])
            # Intended rows can name the north-facing origin of a rotated
            # furnace. Count the four-tile machine once, only if the matching
            # address is among this same paste's accepted positions.
            for q in coords(c.get('intended') or []):
                shifted=offsets.get(q)
                sent.add(shifted if shifted in ok else q)
            sent.update(ok)
            accepted.update(ok)
            if r.get('built') is not None and (end is None or r['built']<=end*3600):finished.update(ok)
        if r.get('row')=='view' and r.get('words','').startswith('read '):
            result=r['result']
            layout=result['layout']['entities']
            for k,b in result['seen'].items():
                x,y,n=k.split('/')[-1].split(',')
                q=(int(x),int(y),n.split('#')[0])
                if b['state']=='standing':seen.add(offsets.get(q,q))
                if (site is None or q in site) and n.startswith('assembling-machine-') and k in layout:
                    rec=dict(layout[k]['attrs']).get('recipe','')
                    if rec in ('production-science-pack','utility-science-pack'):
                        recipes[q]=rec,b['state']
    if not first or not last:raise ValueError(stem+' has no intervals')
    # Replaying a historical order after moving a belt or replacing AM2s
    # with AM1s must retain the prototype the robots actually received.
    historical=site is None
    if historical:
        site=dict.fromkeys(sent-inherited())
    approved=accepted & site.keys()
    confirmed=approved & (seen | finished)
    assert confirmed <= approved <= sent
    if not report:return approved,confirmed,last['tick']
    print(f"\n{stem} at {last['tick']/3600:g} min   {len(site)} new sites")
    print('  New sites submitted / accepted / confirmed by this time',len(sent & site.keys()),len(approved),len(confirmed))
    print('  Net buildings',sum(last['stands'].values())-sum(first['stands'].values()),
          '  Outstanding ghosts',sum(last['ghosts'].values()),'  Paste/wire findings',dict(issues))
    if failures:
        print('  Other rejected actions',sum(failures.values()))
        for (code,action),count in failures.most_common(8):
            print(f'    {count} × {code}  {action}')
    print('  Latest science recipe observations',dict(Counter(recipes.values())))
    if historical:
        return approved,confirmed,last['tick']
    print('  District             planned    accepted   confirmed')
    groups=[Counter(site[q] for q in keys) for keys in (site,approved,confirmed)]
    for name in [*ZONES,'other','defence']:
        print(f'  {name:18}',*(f'{g[name]:10}' for g in groups))
    return approved,confirmed,last['tick']

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('names',nargs='+')
    p.add_argument('--end',type=int)
    p.add_argument('--as-issued',action='store_true',
                   help='Count each play against its own orders, including sites later revised.')
    args=p.parse_args()
    site=None if args.as_issued else sites()
    for stem in args.names:check(stem,site,end=args.end)
