"""Belted flying-frame column on the x207 axis.

From C:/fk/ember with PYTHONPATH=C:/fk use python -B kw_air12.py --build.
Leave off --build to check the compiled column and its shared campus. The
supplied rates are conditional FK calculations, not a live game measurement.
"""
from collections import Counter, defaultdict
from pathlib import Path
import argparse
import json
import math
import re

from fk.api import Catalog, asks, elaborate, force, judge, rate_plan, read_layout, standing_layout
from spine_build import Parts


def header():
    # Preserve both old fluid runs across the entire base and all seven taps.
    # Drop the single battery cell so the two plate feeds can continue south.
    p = Parts()
    for line in Path('kw_framefeed.ent').read_text().splitlines():
        kind,position,*options = line.split()
        x,y = map(int,position.split(','))
        keep = (y <= 80 or y <= 88 and (
            x in (201,202,210,211) or x in (203,204) and y<=85
            or kind=='small-electric-pole'))
        if not keep:
            continue
        if (x,y) in ((204,61),(203,64)):
            line='fast-'+line
        if (x,y)==(202,88):
            # The old underground exit was at y90, beyond this new seam.
            line='transport-belt 202,88 S'
        p.lines.append(line)
    for x in (203,204):
        p.col(x,86,88)
    p.put('pipe-to-ground',206,81,'N')
    p.put('pipe-to-ground',206,88,'S')
    # Three arms share the original green-circuit lane at x214.
    for y in (72,73):
        p.put('long-handed-inserter',212,y,'E')
    p.pole(212,74)
    p.save('kw_air12_feed')


def column():
    p=Parts()
    def put(name,x,y,d=''):
        p.put(name,x-201,y-89,d)
    def belt(x,y,d='S'):
        put('transport-belt',x,y,d)
    def south(x,a,b):
        for y in range(a,b+1):
            belt(x,y)
    def under(x,a,b):
        assert 2<=abs(a-b)<=5
        d='S' if a<b else 'N'
        put('underground-belt',x,a,d+' ug=in')
        put('underground-belt',x,b,d+' ug=out')
    def pipe(x,y):
        put('pipe',x,y)
    def pipe_run(x,*runs):
        for a,b in runs:
            assert 2<=b-a<=10
            put('pipe-to-ground',x,a,'N')
            put('pipe-to-ground',x,b,'S')
    def post(x,y):
        put('small-electric-pole',x,y)
    machines=[]
    def machine(name,kind,y):
        machines.append(f'{name} = {kind} @(6,{y-89}'+
                        (',rot 1' if kind=='Cell' else ',rot 3' if kind=='Motor' else '')+')')

    # The two headers pass under the sulfur line at 101 and stone at 106/107.
    pipe(201,89)
    pipe_run(201,(90,99),(100,109),(110,120),(121,125))
    pipe(206,89)
    pipe_run(206,(90,98),(99,108))
    for x in range(206,210):
        pipe(x,109)
    for y in range(110,124):
        pipe(209,y)
    pipe(201,126)
    put('pipe-to-ground',202,126,'W')
    put('pipe-to-ground',204,126,'E')
    pipe(205,126)
    pipe(205,127)
    for y in range(127,146):
        pipe(204,y)

    # The steel detour leaves both sides of the plate merge open.
    south(202,89,90)
    belt(202,91,'W')
    south(201,91,93)
    belt(201,94,'E')
    south(203,89,91)
    belt(203,92,'W')
    belt(202,92)
    belt(202,93,'E')
    south(204,89,92)
    belt(204,93,'W')
    for x,y in ((202,94),(203,93),(210,89),(211,89)):
        south(x,y,103)
        under(x,104,108)
    south(202,109,122)
    south(203,109,122)
    south(210,109,184)
    south(211,109,145)
    for y in (91,97,103,109):
        post(205,y)

    # Four chemical plants read a two-sided belt over their own output belt.
    south(204,111,123)
    for i in range(4):
        y=111+4*i
        machine(f'cell{i}','Cell',y)
        put('long-handed-inserter',205,y-1,'W')
        put('inserter',205,y,'E')
        post(205,y+1)
    belt(202,123,'W')
    belt(201,123)
    belt(201,124,'E')
    belt(204,124,'W')
    belt(203,124,'W')
    belt(202,124)
    under(202,125,128)
    for y in (129,135,141):
        under(202,y,y+5)
    south(202,147,148)
    belt(202,149,'E')
    south(203,149,183)
    post(209,125)
    post(215,120)
    post(215,125)

    # Feed six engines from the east. Place their outputs over the oil pipe.
    south(203,129,146)
    belt(203,147,'E')
    south(204,147,184)
    for i in range(6):
        y=130+3*i
        machine(f'motor{i}','Motor',y)
        put('long-handed-inserter',209,y-1,'E')
        put('inserter',209,y,'E')
        put('long-handed-inserter',205,y-1,'E')
        pipe(205,y)
        for x in (205,209):
            post(x,y+1)

    # The frame belt turns at the last assembler and returns along the east edge.
    for i in range(12):
        y=151+3*i
        machine(f'bench{i}','Assembler<entity=assembling-machine-2,recipe=flying-robot-frame>',y)
        put('long-handed-inserter',205,y-1,'W')
        put('inserter',205,y,'W')
        put('long-handed-inserter',209,y-1,'W')
        put('inserter',209,y,'E')
        for x in (205,209):
            post(x,y+1)
    south(211,150,184)
    belt(211,185,'E')
    belt(212,185,'N')
    for y in range(184,129,-6):
        under(212,y,y-5)
    belt(212,124,'N')
    belt(212,123,'N')
    for x in range(212,216):
        belt(x,122,'E')

    cells = [f'cell{i}' for i in range(4)]
    motors = [f'motor{i}' for i in range(6)]
    benches = [f'bench{i}' for i in range(12)]
    lines = ['runs = Literal<file="kw_air12.ent"> @(0,0)']
    for i,x in [('engines',10),('boards',9),('oil',0),('steel',1),('copper',2),('iron',3),('acid',5)]:
        item=dict(engines='engine-unit',boards='electronic-circuit',oil='lubricant',
                  steel='steel-plate',copper='copper-plate',iron='iron-plate',acid='sulfuric-acid')[i]
        lines.append(f'port {i}: in {item} @({x},0,n)')
    lines.append('port frames: out flying-robot-frame @(14,33,e)')
    lines.extend(machines)
    def net(name,source,targets,port='feed'):
        if isinstance(source,list):
            source=', '.join(k+'.take' for k in source)
        if isinstance(targets,list):
            targets=', '.join(k+'.'+port for k in targets)
        lines.append(f'net {name}: {source} -> {targets}')
    net('drive','engines',motors)
    net('circuit','boards',motors+benches)
    net('fluid','oil rate=6.75/s',motors,'in1')
    net('electric',motors,benches)
    net('structure','steel',benches)
    net('acidFeed','acid rate=20/s',cells,'in1')
    net('ironFeed','iron',cells)
    net('copperFeed','copper',cells)
    net('batteryIn',cells,benches)
    net('result',benches,'frames')
    kind = '''import Assembler from "machines.fk"
module Motor box (-1,-1) (1,1) {
  a = Literal<file="wetmotor.ent"> @(0,0)
  port in1: in @a.fluid1
  port feed: in @cells box (-1,-1) (1,1)
  port take: out @cells box (-1,-1) (1,1)
}
module Cell box (-1,-1) (1,1) {
  a = Literal<file="kw_air12_cell.ent"> @(0,0)
  port in1: in @a.fluid1
  port feed: in @cells box (-1,-1) (1,1)
  port take: out @cells box (-1,-1) (1,1)
}
module Air12 box (0,0) (14,96) {
'''
    p.save('kw_air12',kind+'  '+'\n  '.join(lines)+'\n}\nrow = Air12 @(201,89)\n')

CHECK_STEMS = ('kw_air12_feed','kw_air12','kw_gold12_relay','kw_gold12')
DIRECTIONS = {0:(0,-1),4:(1,0),8:(0,1),12:(-1,0)}


def supported(stem, module):
    design = elaborate(stem+'.fk',module=module)
    layout = standing_layout(design)
    table = asks(design)
    judged = judge(design,layout,table)
    assert judged.verdict.complete, judged.findings
    # FK's offline rate planner treats a pipe on a boundary as an internal
    # entity, so it supplies no fluid. Expose just the two source tiles as
    # external boundaries in the numeric fixture. Judge and geometry tests
    # always use the actual pipe layout.
    if module=='Air12':
        sources = [e.key for e in layout.entities.values() if e.name=='pipe'
                   and layout.xy(e) in ((0,0),(5,0))]
        assert len(sources)==2
        layout = layout.with_entities(remove=sources)
    rates = rate_plan(design,table,layout=layout)
    assert not rates.short, rates.short
    print(module,'external supplies and outputs per minute',
          {o.items[0]:round(o.planned*60,2) for o in rates.rows if o.kind=='end'})
    return {name:dict(products)[name]*60 for name,count,products in rates.recipes}


def fluid_paths(cells):
    # A buried pipe opens towards its facing, then runs underground away from it.
    pipes={q:(name,d) for q,(name,d) in cells.items() if name in ('pipe','pipe-to-ground')}
    sides={q:set(DIRECTIONS) if name=='pipe' else {d} for q,(name,d) in pipes.items()}
    joins=defaultdict(set)
    for (x,y),ends in sides.items():
        for d in ends:
            dx,dy=DIRECTIONS[d]
            other=(x+dx,y+dy)
            if (d+8)%16 in sides.get(other,()):
                joins[x,y].add(other)
        if len(ends)==1:
            for dist in range(2,11):
                q=(x-dist*dx,y-dist*dy)
                if pipes.get(q)==('pipe-to-ground',(d+8)%16):
                    joins[x,y].add(q)
                    break
    def fill(source):
        reach={source}
        while True:
            new={p for q in reach for p in joins[q]}-reach
            if not new:
                return reach
            reach.update(new)
    acid=fill((2,-23))
    oil=fill((-19,-16))
    assert not acid & oil
    assert {(205,y) for y in range(130,146,3)}<=oil
    assert {(209,y) for y in range(110,123,4)}<=acid
    assert (214,42) in acid
    print('Separate acid and lubricant headers checked from both starter taps.')


def verify(record=None):
    cat=Catalog.load()
    plan=Path('kilnway.plan').read_text()
    for old,new in [('kw_framefeed','kw_air12'),('kw_yellow','kw_gold12')]:
        if 'paste '+old+'.fkp' in plan:
            start=plan.rindex('[\n',0,plan.index('paste '+old+'.fkp'))
            end=plan.index('\n]',plan.index('paste '+old+'.fkp'))+2
            plan=plan[:start]+Path(new+'.plan').read_text().rstrip()+plan[end:]
    from fk.planner import plan as parser
    parsed=parser.parse(plan)
    parser.check(parsed)
    parser.check_names(parsed)
    order = re.findall(r'paste (\w+)\.fkp @(-?\d+),(-?\d+)',plan)
    cells,parts,posts,loads,links = {},{},set(),{},defaultdict(set)
    existing=set()
    anchors={(203,67),(215,115),(228,117),(232,118)}
    def link(a,b):
        assert math.dist(a,b)<=7.5,(a,b)
        links[a].add(b)
        links[b].add(a)
    for stem,dx,dy in sorted(order,key=lambda row:row[0] in CHECK_STEMS):
        if stem in ('kw_orbit','kw_drive'):
            continue
        l=read_layout(stem+'.fkp')
        check=stem in CHECK_STEMS
        if check:
            assert (int(dx),int(dy))==(0,0)
            parts[stem]=l
            for wire in l.wires:
                if wire.colour=='copper':
                    link(l.xy(l.entities[wire.a]),l.xy(l.entities[wire.b]))
        for e in l.entities.values():
            x,y=l.xy(e)
            point=x+int(dx),y+int(dy)
            footprint={(a+int(dx),b+int(dy)) for a,b in l.cells(cat,e)}
            if e.name=='roboport':
                posts.add(point)
            if check:
                if e.name in ('assembling-machine-2','chemical-plant','roboport') or 'inserter' in e.name:
                    loads[point]=footprint
                assert not footprint.intersection(cells), (stem,point,footprint.intersection(cells))
            else:
                existing.update(footprint)
            for q in footprint:
                cells[q]=e.name,l.dir(e) or 0
    assert set(parts)==set(CHECK_STEMS)
    for q in anchors:
        assert cells[q][0]=='small-electric-pole',q
    for stem in ('kw_air12','kw_gold12'):
        for row in re.findall(r'wire @(-?\d+),(-?\d+) small-electric-pole @(-?\d+),(-?\d+) small-electric-pole copper',Path(stem+'.plan').read_text()):
            x,y,i,j=map(int,row)
            assert cells[x,y][0]==cells[i,j][0]=='small-electric-pole'
            link((x,y),(i,j))
    live=set(anchors)
    for _ in links:
        live.update(q for p in tuple(live) for q in links.get(p,()))
    assert not {q for q,v in cells.items() if q not in existing and v[0]=='small-electric-pole'}-live
    for xy,foot in loads.items():
        assert any(max(abs(x-i),abs(y-j))<=2 for x,y in foot for i,j in live),('unpowered',xy)
    print('Footprints and power coverage checked for',len(loads),'devices.')
    fluid_paths(cells)
    for q,d in [((202,88),8),((203,88),8),((204,88),8),((210,88),8),
                ((211,88),8),((215,122),4),((216,122),4),((236,122),8),((243,121),8)]:
        assert cells[q]==('transport-belt',d), (q,cells[q])
    # Verify all machine axes and the matching 4-tile science pitch.
    machines=defaultdict(list)
    for l in parts.values():
        for e in l.entities.values():
            if e.name in ('assembling-machine-2','chemical-plant'):
                machines[dict(e.attrs)['recipe']].append(l.xy(e))
    for recipe,x,start,step,count in [('battery',207,111,4,4),('electric-engine-unit',207,130,3,6),
            ('flying-robot-frame',207,151,3,12),('utility-science-pack',239,141,4,12)]:
        assert sorted(machines[recipe])==[(x,start+step*i) for i in range(count)]
    radius=cat.entity('roboport')['logistic_radius']
    construction=cat.entity('roboport')['construction_radius']
    linked={(8,8),(33,41),(54,0)}
    for _ in posts:
        linked.update(q for q in posts if any(max(abs(x-i),abs(y-j))<=2*radius
                      for x,y in (q,) for i,j in tuple(linked)))
    assert {(219,115),(231,164)}<=linked
    for name,l in parts.items():
        for e in l.entities.values():
            x,y=l.xy(e)
            if y<89:
                continue
            assert any(-construction<=x-i<construction and -construction<=y-j<construction
                       for i,j in linked),(name,e)
    for pt in ((242,134),(254,138)):
        assert any(-radius<=pt[0]-i<radius and -radius<=pt[1]-j<radius for i,j in linked)
    print('Connected campus construction and both science bins checked.')
    if record:
        data=None
        with Path('../.game/ember/plays',record+'.jsonl').open() as f:
            for line in f:
                if 'kw_range.lua' in line and 'hostiles' in line:
                    data=json.loads(json.loads(line)['changed']['lines'][0])
        assert data, 'kw_range.lua terrain observation required'
        wet=set(map(tuple,data['wet']))
        for x,y in set(cells)-existing:
            if x>=198 and y>=30:
                assert (x,y) not in wet
                assert not any(abs(x+.5-i)<2 and abs(y+.5-j)<2 for i,j in data['cliffs']), (x,y)
        print('Surveyed terrain clear in the campus area.')
    air=supported('kw_air12','Air12')
    gold=supported('kw_gold12','Utility12')
    assert math.isclose(air['flying-robot-frame'],27)
    assert math.isclose(gold['utility-science-pack'],540/7)
    assert air['flying-robot-frame']>=gold['utility-science-pack']/3
    print('Supplied frame rate covers all twelve utility benches.')

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--build',action='store_true')
    ap.add_argument('record',nargs='?')
    args=ap.parse_args()
    force(research='none')
    if args.build:
        header()
        column()
    verify(args.record)
