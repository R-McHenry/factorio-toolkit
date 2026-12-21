"""Local belted flight line. Generate with python kw_frames.py, add --test for Oracle."""
from collections import Counter
from pathlib import Path
import sys
from fk.api import Oracle, asks, elaborate, force, read_layout, standing_layout
from make_kilnway import build
from spine_build import Parts

ORIGIN = (189, 110)
INPUTS = (
    ('engines','engine-unit',22),
    ('boards','electronic-circuit',21),
    ('oil','lubricant',15),
    ('steel','steel-plate',7),
    ('cells','battery',9),
)
HEADER = '''import Assembler from "machines.fk"
module Motor box (-1,-1) (1,1) {
  a = Literal<file="wetmotor.ent"> @(0,0)
  port in1: in @a.fluid1
  port feed: in @cells box (-1,-1) (1,1)
  port take: out @cells box (-1,-1) (1,1)
}
'''

def frames(origin=ORIGIN):
    p = Parts()
    lines = ['runs = Literal<file="kw_frames.ent"> @(0,0)']
    for name,item,x in INPUTS:
        lines.append(f'port {name}: in {item} @({x},0,n)')
    lines.append('port frames: out flying-robot-frame @(26,12,e)')

    # Green circuits split toward the frame benches while the other lane
    # feeds the electric engines. Put engines onto the opposite lane.
    p.col(22,0,7)
    p.col(21,0,0)
    p.put('splitter',20,1,'S')
    p.col(21,2,7)
    p.row(15,20,2,'W')
    p.col(14,1,10)
    p.put('pipe',15,0)
    p.put('pipe-to-ground',15,1,'N')
    p.put('pipe-to-ground',15,3,'S')
    for y in range(4,8):
        p.put('pipe',15,y)
    for i,y in enumerate((4,7)):
        lines.append(f'motor{i} = Motor @(18,{y},rot 3)')
        p.put('long-handed-inserter',20,y-1,'E')
        p.put('inserter',20,y,'E')
        p.put('long-handed-inserter',16,y-1,'E')
        p.put('pipe',16,y)
        for x in (16,20):
            p.pole(x,y+1)

    # Steel and batteries share a belt. Output turns once, under all three benches.
    for x in (7,9):p.col(x,0,1)
    p.row(7,7,2)
    p.row(9,9,2,'W')
    p.col(8,2,10)
    p.pole(12,0)
    for i,y in enumerate((5,8,11)):
        lines.append(f'bench{i} = Assembler<entity=assembling-machine-2,recipe=flying-robot-frame> @(11,{y})')
        # Collect the last inputs one tile higher so the belts stop short of export.
        p.put('inserter',13,y+1 if i<2 else y-1,'E')
        p.put('inserter',9,y if i<2 else y-1,'W')
        p.put('long-handed-inserter',9,y-1 if i<2 else y,'E')
        p.pole(13,y-1 if i<2 else y)
        p.pole(9,y+1)
    p.col(7,3,11)
    p.row(7,7,12)
    p.put('underground-belt',8,12,'E ug=in')
    p.put('underground-belt',13,12,'E ug=out')
    p.row(14,26,12)
    users = 'bench0.feed, bench1.feed, bench2.feed'
    lines.extend([
        'net drive: engines -> motor0.feed, motor1.feed',
        'net circuit: boards -> motor0.feed, motor1.feed, '+users,
        'net fluid: oil rate=2.25/s -> motor0.in1, motor1.in1',
        'net electric: motor0.take, motor1.take -> '+users,
        'net structure: steel -> '+users,
        'net batteryIn: cells -> '+users,
        'net result: bench0.take, bench1.take, bench2.take -> frames',
    ])
    Path('kw_frames.ent').write_text('\n'.join(p.lines)+'\n')
    Path('lab_kw_frames.fk').write_text(HEADER+'\n'.join(lines)+'\n')
    Path('kw_frames.fk').write_text(HEADER+'module Frames box (0,0) (26,12) {\n  '+
        '\n  '.join(lines)+f'\n}}\nrow = Frames @({origin[0]},{origin[1]})\n')
    build('kw_frames')

def test():
    d = elaborate('lab_kw_frames.fk')
    t = asks(d)
    l = standing_layout(d)
    def signature(layout,dx,dy):
        for e in layout.entities.values():
            x,y = e.piece.xy(layout.node)
            yield e.name,x-dx,y-dy,e.piece.dir(layout.node) or 0,tuple(sorted(e.attrs))
    assert Counter(signature(l,0,0)) == Counter(signature(read_layout('kw_frames.fkp'),*ORIGIN))
    with Oracle(research='none') as o:
        paste = o.paste(l,design=d,table=t)
        for name,item,x in INPUTS:
            o.supply(d,t,'.'+name,item=item,rate=5,paste=paste)
        o.sink(d,t,'.frames',rate=15,intermittent=False,paste=paste)
        o.advance(3600*2)
        o.measured(d,t,paste=paste)
        o.advance(3600*4)
        output = o.measured(d,t,paste=paste)
        rate = next(r.got*60 for r in output.rows if r.port=='.frames')
        print('frames/min:',rate,flush=True)
        if rate<6:
            a = o.reading(None)
            print([(e.piece.xy(a.layout.node),a.seen[k].doing,a.seen[k].holds)
                   for k,e in a.layout.entities.items() if 'assembling' in e.name])
            raise AssertionError('Under 6 frames/min')

if __name__=='__main__':
    force(research='none')
    frames()
    if '--test' in sys.argv:
        test()
