"""First eastern smelter. Run with --plan to compile new stamps, --check to verify.

integrate(text) is pure: old plan -> revised plan. The physical 24-furnace
row remains interchangeable with kilnway_iron after its 14 upgrades.
"""
from kw_shopreach import REACH, EAST, SPANS
from collections import defaultdict
from pathlib import Path
import argparse, math, re
from fk.api import Catalog, read_layout, read_reading
from spine_build import Parts

PREFIX = 'kw_firstmill_'
REPLACE = dict(gantrybridge='bridge', gt_reach='reach', gt_east1='east1',
               gt_east2='east2', kw_eastcap_trunk='trunk',
               kw_eastcap_lead='lead', kilnway_iron='front')
RELAYS = dict(reach=REACH, east1=EAST, east2=(198,3), cross=(248,-23))


def lines(stem):
    for row in Path(stem+'.fkp').read_text().splitlines():
        if row.startswith('e '):
            yield row.split(' ',2)[2]


def build():
    # Preserve literal world positions, including the ore junctions.
    for stem,tag in REPLACE.items():
        p=Parts()
        for row in lines(stem):
            kind,coord,*rest=row.split()
            x,y=map(int,coord.split(','))
            if kind=='roboport': continue
            if tag in ('lead','trunk') and kind=='underground-belt': continue
            if tag=='front' and kind!='transport-belt':
                if y>47: continue
                if kind=='steel-furnace': row='stone-furnace '+coord
            p.lines.append(row)
        for x,y in SPANS.get(tag,()): p.pole(x,y)
        if tag in RELAYS: p.put('roboport',*RELAYS[tag])
        if tag=='trunk':
            p.col(245,-52,-5)
            p.row(233,244,-4,'W')
        if tag=='lead':
            p.row(248,259,-53,'W')
            p.row(264,275,-53,'W')
        p.save(PREFIX+tag)
    p=Parts()
    p.put('roboport',*RELAYS['cross'])
    p.pole(248,-21)
    p.save(PREFIX+'cross')
    p=Parts()
    for row in lines('kilnway_iron'):
        kind,coord,*rest=row.split()
        if kind!='transport-belt' and int(coord.split(',')[1])>47:
            p.lines.append(' '.join([kind,coord]+(rest if kind=='inserter' else [])))
    p.save(PREFIX+'back')


def integrate(text):
    if 'oreReach: paste kw_firstmill_cross' in text: return text
    def sub(before,after):
        nonlocal text
        assert text.count(before)==1,(before,text.count(before))
        text=text.replace(before,after)
    for stem,tag in REPLACE.items():
        sub('paste '+stem+'.fkp','paste '+PREFIX+tag+'.fkp')
    for tag,lead,first in [('reach','78,44','77,51'),('east1','127,21','130,27')]:
        paste=f'  {tag}: paste {PREFIX}{tag}.fkp @0,0 ghosts strict'
        sub(paste,paste+f'\n  wire @{lead} small-electric-pole @{first} small-electric-pole copper')
    sub('when done bridge and have transport-belt >= 220','when done bridge')
    sub('  wire @267,-19 small-electric-pole @273,-19 small-electric-pole copper',
        '''  wire @267,-19 small-electric-pole @273,-19 small-electric-pole copper
  oreReach: paste kw_firstmill_cross.fkp @0,0 ghosts strict
  wire @249,-19 small-electric-pole @248,-21 small-electric-pole copper''')
    sub('''  when done bridge and done east3 and research advanced-material-processing
  # Issue the mill with the retrofit. Let the first port determine physical reach.
  when done auto''','''  # The first fourteen stone furnaces can smelt all eight lead drills.
  when done bridge and done east3''')
    sub('when done east3 and built lead','when done east3 and done lead')
    # Feed both immediate destinations. The shop and bypass can be built later.
    left=text.index('  bins: paste sb_ironbin.')
    right=text.index('\n]',left)
    outlets=text[left:right]
    text=text[:left]+text[right+1:]
    sub('  when done east3 and done shopGrid',
        '  when built oreReach and done shopGrid')
    sub('  when done east3\n  minePort:', '  when built oreReach\n  minePort:')
    sub('when done east3 and done balanced and done eastOre','when done balanced and built eastOre')
    sub('  secondOre: paste kw_ore2.fkp', '  when built eastOre\n  secondOre: paste kw_ore2.fkp')
    sub('''  when built minePort and done mill and done shop
  backhaul: paste kw_iron_return.fkp @0,0 ghosts strict''',''']
[
  when done steelrow and done shopGrid
  backhaul: paste kw_iron_return.fkp @0,0 ghosts strict''')
    orders=['','[','  when done steelrow',outlets,']',
            '# Extra 16 ovens for the eastern starter row, from the steam shop.',
            '[','  when done spareOvens','  at 116m30s','  carry stone 40 in @-38,-17',
            '  at 118m30s','  carry stone 40 in @-38,-17',']',
            '# Commission from the head down. Upgrade each pair in place.',
            '[','  when built mill and research advanced-material-processing',
            '  millTail: paste kw_firstmill_back.fkp @0,0 ghosts strict',
            '  when made steel-furnace >= 36']
    for y in range(35,48,2):
        orders.append('  when free steel-furnace >= 2')
        orders.extend(f'  upgrade @{x},{y} stone-furnace steel-furnace' for x in (88,93))
    before=text.index('\n# Northern copper, metal bus',text.index('  localSteel:'))
    return text[:before]+'\n'.join(orders+[']',''])+text[before:]


def check(plan=None):
    from fk.planner import plan as parser
    from kw_masonry import terrain
    from kw_eastcap import check as drill_test
    plan=integrate(Path('kilnway.plan').read_text() if plan is None else plan)
    assert plan.index('  millTail:') < plan.rindex('\n)\nend '), 'Mill orders must run in parallel'
    parsed=parser.parse(plan)
    parser.check(parsed)
    parser.check_names(parsed)
    cat=Catalog.load()
    stems={PREFIX+tag for tag in (*REPLACE.values(),'back','cross')}
    sites=re.findall(r'paste (\w+)\.fkp @(-?\d+),(-?\d+)',plan)
    for name in stems: assert sites.count((name,'0','0'))==1,name
    feed = 'kw_headwater_iron' if 'kw_headwater_iron.fkp' in plan else 'kw_firsthead'
    fuel = 'kw_headwater_coal' if 'kw_headwater_coal.fkp' in plan else 'sb_coal'
    for name in (feed,fuel):assert sites.count((name,'0','0'))==1,name
    old,own,ports,loads,poles={}, {}, {}, {}, set()
    mine,allstamps={},{}
    live=read_reading('history90_layout.json').layout
    base={(42,44),(56,-6)}
    roots={(8,8),(33,41)}
    for stem,a,b in [('starter',0,0),*sites]:
        l=live if stem=='starter' else read_layout(stem+'.fkp')
        allstamps[stem]=l
        for e in l.entities.values():
            pos=tuple(i+int(j) for i,j in zip(l.xy(e),(a,b)))
            foot={(x+int(a),y+int(b)) for x,y in l.cells(cat,e)}
            if e.name=='roboport': ports[pos]=foot
            if e.name.endswith('electric-pole'): poles.add(pos)
            if stem in stems:
                assert not foot & own.keys(),(stem,pos)
                if e.name in ('inserter','electric-mining-drill'): loads[pos]=foot
            target=own if stem in stems else old
            for q in foot:
                target[q]=stem,e.name
                if stem in stems or stem in (fuel,feed,'sb_head','kw_orepair','gt_entry',
                        'gt_spur','sb_ironbin','kw_stocktap','kw_iron_return','kw_eastcap_rest'):
                    mine[q]=e.name,l.dir(e) or 0,dict(e.attrs).get('ug')
    conflict=old.keys() & own.keys()
    assert not conflict, [(q,own[q],old[q]) for q in conflict]
    _,blocked,_,chunks=terrain()
    assert not own.keys() & blocked, own.keys() & blocked
    previous={q for name in REPLACE for l in (read_layout(name+'.fkp'),)
              for e in l.entities.values() for q in l.cells(cat,e)}
    for x,y in own.keys()-previous:
        assert (x//32,y//32) in chunks,('unknown terrain',x,y)

    # Grow the electric graph with each port. A future port cannot unlock
    # any of its own prerequisite poles. Use only ordered copper wires.
    links=defaultdict(set)
    # The fuel tap poles are tied inside the FK head instead of by plan wires.
    for stem in (feed,'kw_stores_arms','kw_armspan','kw_poles','sb_grid',PREFIX+'east1',PREFIX+'reach'):
        l=allstamps[stem]
        for w in l.wires:
            if w.colour=='copper':
                a,b=l.xy(l.entities[w.a]),l.xy(l.entities[w.b])
                assert a in poles and b in poles and math.dist(a,b)<=7.5,(a,b)
                links[a].add(b)
                links[b].add(a)
    for a,b,c,d in re.findall(r'wire @(-?\d+),(-?\d+) [a-z]+-electric-pole @(-?\d+),(-?\d+) [a-z]+-electric-pole copper',plan):
        i,j=(int(a),int(b)),(int(c),int(d))
        if i in poles and j in poles and math.dist(i,j)<=7.5:
            links[i].add(j)
            links[j].add(i)
    r=cat.entity('roboport')['construction_radius']
    def covered(q):
        return any(-r<=q[0]-x<r and -r<=q[1]-y<r for x,y in roots)
    def power():
        reached=set(base)
        stack=list(reached)
        while stack:
            for q in links[stack.pop()]-reached:
                if covered(q):
                    reached.add(q)
                    stack.append(q)
        return {(x+i,y+j) for x,y in reached for i in range(-2,3) for j in range(-2,3)}
    assert base<=poles and roots<=ports.keys()
    for q in [(54,0),REACH,(127,88),EAST,RELAYS['east2'],RELAYS['cross']]:
        assert min(max(abs(q[0]-a),abs(q[1]-b)) for a,b in roots)<=50
        assert all(covered(t) for t in ports[q]),('unreachable port',q)
        assert power() & ports[q],('port lacks power',q)
        roots.add(q)
    for q in own:
        assert covered(q),('reach',q)
    bins=(96,) if 'extraBin: paste kw_stores_post.' in plan else (95,96)
    for q in ((51,26),(89,60),*((x,59) for x in bins)): loads[q]={q}
    # The bus connects the mill to the shared shop and belt-upgrade port.
    for q in ((270,-22),(127,88),(222,-67)):
        assert q in ports and min(max(abs(q[0]-a),abs(q[1]-b)) for a,b in roots)<=50
    grid=power()
    for q,foot in loads.items():
        assert foot & grid,('no power',q)

    # The two downstream ore junctions and both drill stages are unchanged.
    # Check both original junction geometry and surface runs in this plan.
    for name in ('gt_east1','gt_east2'):
        for row in lines(name):
            if not row.startswith('roboport '): assert row in lines(PREFIX+REPLACE[name])
    stages={k:allstamps['kw_eastcap_rest' if k=='rest' else PREFIX+k] for k in ('trunk','lead','rest')}
    for full in (False,True): drill_test(stages,full,head=feed)
    assert not any(e.name=='underground-belt' for l in stages.values() for e in l.entities.values())
    def expect(point,name,d=0,ug=None):
        assert mine.get(point)==(name,d,ug),(point,mine.get(point),name,d,ug)
    assert old[50,26]==('starter','transport-belt')
    if fuel=='kw_headwater_coal':
        expect((51,26),'inserter',12)
        assert 'upgrade @51,26 inserter fast-inserter' in plan
    else:
        expect((51,26),'fast-inserter',12)
    for x in range(52,82): expect((x,26),'transport-belt',4)
    taps=feed=='kw_headwater_iron'
    for x in (82,94): expect((x,26),'transport-belt' if taps else 'splitter',4)
    for x in (83,84,85,86,87,88,92,93): expect((x,26),'transport-belt',4)
    expect((89,26),'underground-belt',4,'in')
    expect((91,26),'underground-belt',4,'out')
    for x,d in ((84,4),(96,12)):
        if taps:
            expect((x,26),'transport-belt',4)
            expect((x,27),'inserter',0)
            pole=(86 if x==84 else 94,29)
            assert pole in poles and (x,27) in grid, ('fuel tap power',x)
        else:
            expect((x-1,27),'transport-belt',4)
            expect((x,27),'transport-belt',8)
        for y in range(28,32): expect((x,y),'transport-belt',8)
        expect((x,32),'transport-belt',d)
    for x in (85,90,95):
        for y in range(34 if x==90 else 32,58):
            expect((x,y),'transport-belt',8)
    for y in range(35,58,2):
        for x in (88,93):
            expect((x,y),'stone-furnace' if y<=47 else 'steel-furnace')
            if y<=47: assert f'upgrade @{x},{y} stone-furnace steel-furnace' in plan
        for x in (86,89,91,94): expect((x,y),'inserter',12 if x<90 else 4)
    for y in (58,59): expect((90,y),'transport-belt',8)
    for x in range(90,97): expect((x,60),'transport-belt',4)
    for x in bins:
        expect((x,59),'inserter',8)
        expect((x,58),'storage-chest')
    expect((89,60),'fast-inserter',4)
    expect((88,60),'transport-belt',8)
    q=(88,61)
    while q!=(-1,61):
        if mine[q][2]=='in':
            expect(q,'underground-belt',12,'in')
            q=(q[0]-2,61)
            expect(q,'underground-belt',12,'out')
        else: expect(q,'transport-belt',12)
        q=(q[0]-1,61)
    expect(q,'transport-belt',12)
    print('First mill:',len(own),'tiles clear, four relays powered, fuel and outlets connected.')
    print('Initial min(8*30,14*18.75) = 240/min. Final min(32*30,24*37.5) = 900/min.')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--plan',action='store_true',help='Regenerate the nine FK stamps')
    p.add_argument('--check',action='store_true',help='Read-only checks (default)')
    args=p.parse_args()
    if args.plan: build()
    check()
