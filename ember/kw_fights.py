"""Check each ordered strike against later physical observations.

Run python -B kw_fights.py kw_orebridge300 kw_swarmworks240.
Include every patrol, even with several checks in the same minute. A volley
is an order. Only a later sweep can show that the target tile is clear.
"""
from collections import Counter
import json
from math import floor
import sys
from kw_window import read,record


def sweeps(name):
    by_tick={}
    with record(name,'.jsonl').open('rb') as f:
        for line in f:
            if b'kw_patrol.lua' not in line or b'patrol' not in line or not line.endswith(b'\n'):continue
            action=json.loads(line)
            for reply in (action.get('changed') or {}).get('lines',[]):
                if '"patrol"' not in reply:continue
                row=json.loads(reply)
                by_tick[row['at']]=row
    return [by_tick[t] for t in sorted(by_tick)]


def follow(rows):
    """Retain the first strike time and count retries for each live site."""
    pending={}
    cleared=[]
    for r in rows:
        worms={tuple(p) for p in r['worms']}
        nests={tuple(p) for p in r['nests']}
        for q in list(pending):
            if q not in worms|nests:
                cleared.append(dict(pending.pop(q),clear=r['at']))
        if not r['volley'] or not r.get('target'):continue
        q=tuple(map(floor,r['target']))
        if q not in worms|nests:continue
        entry=pending.setdefault(q,dict(tile=q,start=r['at'],waves=0,worm=q in worms))
        entry['waves']+=1
    return cleared,list(pending.values())


def nearby_worms(rows):
    """Include worms beside a spawner that disappeared between sweeps.

    Fixed raid stamps also kill spawners. Never attribute these kills to
    a particular wave or assume the source of global robot losses.
    """
    contacts=set()
    for a,b in zip(rows,rows[1:]):
        gone=set(map(tuple,a['nests']))-set(map(tuple,b['nests']))
        for x,y in b['worms']:
            if any((x-u)**2+(y-v)**2<=22**2 for u,v in gone):contacts.add((x,y))
    return contacts


def report(name):
    rows=sweeps(name)
    minutes=read(name)
    def losses(b):
        lost=b['alerts']['lost']
        return Counter({k:lost.get(k,0) for k in ('construction-robot','logistic-robot','roboport')})
    lost=losses(minutes[max(minutes)])-losses(minutes[min(minutes)])
    print(name,'through',max(minutes)/3600,'minutes. All causes',dict(lost))
    if not rows:
        print('No patrol reading yet.')
        return
    cleared,pending=follow(rows)
    print(len(rows),'sweeps,',sum(r['volley']>0 for r in rows),'volleys including stragglers.',
          len(cleared),'targeted sites later clear,',len(pending),'unconfirmed.')
    if cleared:
        seconds=sorted((r['clear']-r['start'])//60 for r in cleared)
        print('Cleared worms',sum(r['worm'] for r in cleared),'repeat strikes',
              sum(r['waves']-1 for r in cleared),'longest confirmed clearance',seconds[-1],'s.')
    for r in pending:
        print('Check',r['tile'],'worm' if r['worm'] else 'spawner',r['waves'],'waves,',
              (rows[-1]['at']-r['start'])//60,'s since first order.')
    contacts=nearby_worms(rows)
    survivors=contacts.intersection(map(tuple,rows[-1]['worms']))
    print(len(contacts),'worm sites observed beside fallen nests. Still occupied',sorted(survivors))
    r=rows[-1]
    print('Last sweep',round(r['at']/3600,2),'minutes.',sum(r['rows']),'mines on loop.',
          len(r['nests']),'spawners,',len(r['worms']),'worms,',r['units'],'units. Closed',r['closed'])


if __name__=='__main__':
    for name in sys.argv[1:]:report(name)
