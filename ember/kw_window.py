"""Compare common game ticks or run an observation from the single Kilnway plan.

  python -B kw_window.py kw_spring136 kw_watch132 --start 115 --end 132
  python -B kw_window.py --play kw_next --end 127
"""
from pathlib import Path
import argparse,json,re,sys

BASE=Path('../.game/ember')
ITEMS=('iron-plate steel-plate copper-plate stone-brick transport-belt underground-belt splitter '
    'inserter long-handed-inserter fast-inserter assembling-machine-1 assembling-machine-2 '
    'storage-chest small-electric-pole roboport construction-robot electric-mining-drill steel-furnace pipe pipe-to-ground '
    'steam-engine boiler firearm-magazine explosives land-mine electronic-circuit advanced-circuit battery '
    'automation-science-pack logistic-science-pack chemical-science-pack production-science-pack '
    'utility-science-pack space-science-pack processing-unit low-density-structure rocket-fuel '
    'uranium-ore uranium-fuel-cell rocket-part').split()


def record(stem,ext):
    if not re.fullmatch(r'[a-zA-Z0-9_-]+',stem):
        raise ValueError('Pass a record name without path or extension.')
    return BASE/'plays'/(stem+ext)


def read(stem):
    rows={}
    patrol=None
    with record(stem,'.jsonl').open(encoding='utf8') as f:
        for line in f:
            if 'kw_patrol.lua' in line and 'patrol' in line:
                action=json.loads(line)
                for reply in (action.get('changed') or {}).get('lines',[]):
                    if '"patrol"' in reply:
                        patrol=json.loads(reply)
            if '"interval"' not in line:continue
            r=json.loads(line)
            if r.get('row')=='interval':
                if patrol:r['patrol']=patrol
                rows[r['tick']]=r
    if not rows:raise ValueError('No interval readings in '+stem)
    return rows


def report(series,start=None,end=None):
    common=set.intersection(*(set(d) for d in series.values()))
    times=sorted(t for t in common if (start is None or t>=3600*start) and
                 (end is None or t<=3600*end))
    if len(times)<2:raise ValueError('Need two or more common observation ticks.')
    a,b=times[0],times[-1]
    last=next(t for t in times if t>=b-5*3600)
    print(f'Shared game minutes {a/3600:g} to {b/3600:g}. Recent window {(b-last)/3600:g} min.')
    totals=[]
    for name,d in series.items():
        prev,now=d[a],d[b]
        def change(field,key,since=a):
            return now[field].get(key,0)-d[since][field].get(key,0)
        def combat(k):
            return sum(now['alerts'].get(k,{}).values())-sum(prev['alerts'].get(k,{}).values())
        low,at=min((d[t]['power']['0']['met'],t) for t in times)
        tech,progress=now['research'][:2]
        print(f'\n{name}    {tech} {progress:.1%}    builders {sum(now["robots"])} '
              f'({now["robots"][1]} idle)    grid minimum {low:.1%} at {at/3600:g}m')
        print(f'  Kills {combat("kills")}    losses {combat("lost")}    open ghosts {sum(now["ghosts"].values())}')
        patrol=now.get('patrol')
        if patrol:
            print(f'  Patrol at {patrol["at"]/3600:g}m    rows {patrol["rows"]}    missing {patrol["missing"]}    '
                  f'nests {len(patrol["nests"])}    worms {len(patrol["worms"])}    units {patrol["units"]}    '
                  f'volley {patrol["volley"]}    closed {patrol["closed"]}')
        def owed(k):return now['owed'].get(k,0)
        def missing(k):return now['ghosts'].get(k,0)
        paused=sorted((owed(k),k) for k in ITEMS if owed(k)>0 and change('made',k,last)==0)
        print('  Orders with zero recent production   '+(', '.join(f'{k} {n}' for n,k in reversed(paused[-6:])) or 'none'))
        totals.append({k:(change('made',k),change('made',k,last),change('stands',k),
                         now['stock'].get(k,0),missing(k),owed(k)) for k in ITEMS})
    print('\n'+f'{"Item":26}'+''.join(f'{k:>36}' for k in series))
    print(' '*26+f'{"made  last  live stock ghost  owed":>36}'*len(series))
    for k in ITEMS:
        if not any(any(t[k]) for t in totals):continue
        print(f'{k:26}'+''.join(''.join(f'{n:6d}' for n in t[k]) for t in totals))
    print('Live is the net change in standing buildings. Stock, ghosts and orders are end values.')
    return a,b


def window(minutes):
    source=Path('kilnway.plan').read_text(encoding='utf8')
    m=re.search(r'(?m)^end (\d+)m\s*\Z',source)
    if not m or not source.startswith('from steady50_ninety\n'):
        raise ValueError('Expected the continuous Kilnway campaign.')
    if not 90<minutes<=int(m[1]):raise ValueError('Observation must be inside the campaign.')
    from fk.planner import plan as parser
    s=source[:m.start()]+f'end {minutes}m\n'
    doc=parser.parse(s)
    parser.check(doc)
    parser.check_names(doc)
    return s


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('names',nargs='*')
    ap.add_argument('--start',type=int)
    ap.add_argument('--end',type=int)
    ap.add_argument('--play',metavar='NEW_RECORD')
    args=ap.parse_args()
    code=0
    if args.play:
        if not args.end:ap.error('Give the observation minute with --end.')
        import kw_looks as k
        source=window(args.end)
        path=record(args.play,'.plan')
        if record(args.play,'.jsonl').exists() or path.exists():ap.error('Use a fresh record name.')
        # FK resolves every relative layout and Lua reference beside the plan.
        # Use an exclusive sibling while playing and archive the copy afterward.
        local=Path('preview_'+args.play+'.plan')
        with local.open('x',encoding='utf8',newline='\n') as f:f.write(source)
        k.install()
        try:
            code=k.field.main(['sim','play',str(local),'--folder',str(BASE),'--new-record','--record',args.play])
        finally:
            if not path.exists():local.rename(path)
        if not record(args.play,'.jsonl').exists():return code or 1
        args.names.append(args.play)
    if not args.names:ap.error('Give at least one record name or --play.')
    rows={s:read(s) for s in args.names}
    if args.play and len(rows[args.play])<2:
        print('Stopped before a second interval. Check',record(args.play,'.log'))
        return code or 1
    report(rows,args.start,args.end)
    if args.play:
        final=max(rows[args.play])
        print(f'Recorded through {final/3600:g}m. FK exit status {code}.')
        if final<args.end*3600:return code or 1
    return code


if __name__=='__main__':sys.exit(main())
