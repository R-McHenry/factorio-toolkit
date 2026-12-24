"""Ask FK which named routes survive the construction gaps in a single survey.

python -B kw_netwatch.py kw_orefront145 scholar_steel researchdrive blueboost
python -B kw_netwatch.py kw_southlead98 pit_south pit_north

For single-site FK stamps in world coordinates. This tests the intended design
with missing pieces and mismatched belts removed. It does not measure flow, infer unobserved material,
or substitute another machine after an upgrade. No game connection is needed.
"""
import argparse
from collections import Counter
from functools import lru_cache
import re

from fk.api import asks, elaborate, force, judge, standing_layout
from kw_census import events

DEFAULT=('returnlift','toolfeed','copperyard','portworks','stoneworks','pressline','armshop','doublehand','firstshift_iron','foundryarms_iron','sprint_north','twintap_run',
         'mineunlock_direct','mineunlock_arms','mineunlock_supply',
         'clockwork','armworks','rigshop','ironworks','relayworks_steel','steelexport',
         'pit_south','pit_north','steelcut','scholar_steel','scholar_motors','researchdrive','motorsupply',
         'blueboost','underdrive','pitcross','deepcut','armfeed','amspur','westtunnel','westport',
         'machinefeed','linepress','linepress_out','presslift_gears','scholar_east')


@lru_cache(None)
def source(stem):
    if stem in ('returnlift','walllift'):
        from kw_pitstart import routed
        design,table,layout=routed(stem)
    elif stem in ('crank','underdrive','rigshop','clockwork'):
        # Judge the actual routes. The starter long arm machine and bin
        # are already built by the time the four new gear sites are issued.
        from fk.api import read_layout
        contract='crank' if stem=='underdrive' else stem
        design=elaborate('kw_'+contract+'.fk')
        layout=read_layout('kw_'+stem+'.fkp')
        if stem=='clockwork':
            parent=standing_layout(design)
            layout=parent.with_entities(add=[
                parent.entity(k,e.name,*layout.xy(e),layout.dir(e) or 0,e.attrs)
                for k,e in layout.entities.items() if k not in parent.entities])
        table=asks(design)
    elif stem=='die':
        # The temporary blank press and its later recipe occupy the same site.
        # Judge the routed design including the borrowed iron belt.
        from kw_die import routed
        design,table,layout=routed()
    else:
        design=elaborate('kw_'+stem+'.fk')
        layout=standing_layout(design)
        table=asks(design)
    full=judge(design,layout,table)
    assert design.nets and full.verdict.complete,(stem,full.verdict)
    target={(*layout.xy(e),e.name):k for k,e in layout.entities.items()}
    assert len(target)==len(layout.entities)
    return design,table,layout,target


def surveys(run,stems,until=None):
    """Use the last read covering the centre of every entity in each stamp."""
    targets={s:source(s)[-1] for s in stems}
    # A rotated square furnace has a different FK anchor. Factorio reads
    # it back facing north. Match only the identical four occupied tiles.
    from fk.api import Catalog
    cat=Catalog.load()
    aliases={}
    for s,points in targets.items():
        layout=source(s)[2]
        for (x,y,n),k in points.items():
            if n!='stone-furnace':continue
            cells=layout.cells(cat,layout.entities[k])
            q=next(p for p in cells if set(cat.cells(n,p,0))==cells)
            aliases[s,x,y,n]=(*q,n)
    wanted=set().union(*targets.values(),aliases.values())
    latest={}
    for event in events(run,(b'"view"',),until):
        if event.get('row')!='view':continue
        tick=event['tick']
        if until is not None and tick>until:continue
        box=re.match(r'read (-?\d+),(-?\d+),(-?\d+),(-?\d+)',event.get('words',''))
        if not box:continue
        left,top,right,bottom=map(int,box.groups())
        whole=[s for s,g in targets.items() if all(
            left<=x<=right and top<=y<=bottom for x,y,_ in g)]
        if not whole:continue
        seen={}
        facing={}
        recipes={}
        for k,v in event['result']['seen'].items():
            x,y,n=k.split('/')[-1].split(',')
            q=int(x),int(y),n.split('#')[0]
            if q in wanted and (q not in seen or v['state']=='standing'):
                seen[q]=v['state']
                if v['state']=='standing' and q[2].startswith('assembling-machine'):
                    e=event['result']['layout']['entities'][k]
                    recipes[q]=dict(e['attrs']).get('recipe')
                if v['state']=='standing' and q[2].endswith(('belt','splitter')):
                    e=event['result']['layout']['entities'][k]
                    direction=int(re.findall(r'-?\d+',e['piece'])[2])
                    facing[q]=(direction,dict(e['attrs']).get('ug'))
        for s in whole:
            row={}
            for p in targets[s]:
                q=aliases.get((s,*p),p)
                if q in seen:row[p]=seen[q]
            # A staged turn can use the exact site and item already
            # standing. Compare against this module's final orientation.
            layout=source(s)[2]
            for p in row.keys() & recipes.keys():
                expected=dict(layout.entities[targets[s][p]].attrs).get('recipe')
                if expected and recipes[p]!=expected:row[p]='wrong-recipe'
            for p in row.keys() & facing.keys():
                e=layout.entities[targets[s][p]]
                if facing[p]!=(layout.dir(e) or 0,dict(e.attrs).get('ug')):
                    row[p]='misaligned'
            if tick>=latest.get(s,(-1,))[0]:
                latest[s]=(tick,row)
    return latest


def grade(stem,seen):
    d,table,layout,target=source(stem)
    missing=[p for p in target if seen.get(p)!='standing']
    reduced=layout.with_entities(remove=[target[p] for p in missing])
    result=judge(d,reduced,table)
    broken=[n.net.split('/')[-1] for n in result.nets
            if not n.connected or n.leaks or not n.met]
    return missing,broken,result


def report(run,stems,until=None):
    force(research='none')
    records=surveys(run,stems,until)
    print(run,'| FK routes using matching sites and belt directions')
    for stem in stems:
        if stem not in records:
            print(stem,'no complete area read')
            continue
        tick,seen=records[stem]
        tag=f'{tick//3600}m{tick//60%60:02d}s {stem}'
        n=len(source(stem)[-1])
        if not seen:
            print(tag,'no matching sites')
            continue
        missing,broken,result=grade(stem,seen)
        count=Counter(name for x,y,name in missing)
        status='routes complete' if result.verdict.complete else 'routes incomplete'
        print(tag,f'{n-len(missing)}/{n} matching',status,
              f'{len(broken)}/{len(result.nets)} affected nets',', '.join(broken[:12]),'...' if len(broken)>12 else '')
        if missing:
            print('   ',sum(st=='ghost' for st in seen.values()),'ghosts,',
                  n-len(seen),'unmatched,',sum(st=='misaligned' for st in seen.values()),
                  'wrong belt direction or underground end,',sum(st=='wrong-recipe' for st in seen.values()),
                  'wrong recipe, gaps by type',dict(count))
            if len(missing)<=10:
                print('    '+' '.join(f'{x},{y} {name} {seen.get((x,y,name),"absent")}' for x,y,name in sorted(missing)))


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('run')
    cli.add_argument('stems',nargs='*')
    cli.add_argument('--minute',type=int)
    args=cli.parse_args()
    report(args.run,args.stems or DEFAULT,None if args.minute is None else args.minute*3600)
