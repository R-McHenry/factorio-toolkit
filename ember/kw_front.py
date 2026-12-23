"""Play Kilnway continuation plans, and audit the actual recorded fighting."""
import argparse
from collections import Counter
import json
from pathlib import Path
import kw_window as window

FOLDER=Path('../.game/ember-parallel')


def play(name,record):
    import kw_looks as k
    k.install()
    k.field.driver.CHECKPOINT_TICKS=30*3600
    return k.field.main(['sim','play',name,'--folder',str(FOLDER),
                         '--new-record','--record',record,'--fresh'])


def report(name):
    rows=window.read(name)
    start=rows[min(rows)]
    print('minute  fixed except mines  outstanding  ports  robots  active mines  spare mines  current research')
    for tick,r in rows.items():
        if tick not in (min(rows),max(rows)) and tick%10800:continue
        m=r['stands'].get('land-mine',0)
        print(f'{tick/3600:6.2f}',window.structures(r)-m,sum(r['ghosts'].values()),
              r['stands']['roboport'],sum(r['robots']),m,r['stock'].get('land-mine',0),
              r['research'][0],round(100*r['research'][1]))
    print('Pending',r['ghosts'])
    lost=Counter(r['alerts']['lost'])-Counter(start['alerts']['lost'])
    print('Losses since load',dict(lost))
    made=Counter(r['made'])-Counter(start['made'])
    print('Produced', {k:made[k] for k in window.ITEMS if made[k]})
    threats=[]
    with window.record(name,'.jsonl').open(encoding='utf8') as f:
        for line in f:
            if 'kw_assault.lua' not in line and 'kw_threat.lua' not in line:continue
            for item in (json.loads(line).get('changed') or {}).get('lines',[]):
                if not item.startswith('{'):
                    print('Check',item[:160])
                    continue
                out=json.loads(item)
                if out.get('volley'):
                    print(round(out['at']/3600,2),out['sector'],out['target'],out['volley'],'orders')
                if 'nests' in out:threats.append(out)
    if threats:
        t=threats[-1]
        print('Last survey',round(t['tick']/3600,2),t['groups'])
        for k in ('nests','worms'):
            print(k,[(x,y) for x,y,p in t[k] if -390<x<470 and -325<y<240])


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('record')
    parser.add_argument('--play',metavar='PLAN')
    args=parser.parse_args()
    if args.play:raise SystemExit(play(args.play,args.record))
    report(args.record)
