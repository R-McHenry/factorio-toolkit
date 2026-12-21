"""Local belted flight line. Generate with python kw_frames.py, add --test for Oracle."""
from collections import Counter
from pathlib import Path
import sys
from fk.api import Oracle, asks, elaborate, force, read_layout, standing_layout
from make_kilnway import build
from spine_build import Parts

ORIGIN = (189, 122)
INPUTS = (
    ('engines','engine-unit',5),
    ('boards','electronic-circuit',6),
    ('oil','lubricant',12),
    ('steel','steel-plate',18),
    ('cells','battery',20),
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
    lines.append('port frames: out flying-robot-frame @(26,10,e)')

    # Through lane supplies the motors. Sideload the other branch onto the
    # west lane of the center belt and drop motors onto its east lane.
    p.col(5,0,7)
    p.col(6,0,0)
    p.put('splitter',6,1,'S')
    p.col(6,2,7)
    p.row(7,12,2)
    p.col(13,1,14)
    p.put('pipe',12,0)
    p.put('pipe-to-ground',12,1,'N')
    p.put('pipe-to-ground',12,3,'S')
    for y in range(4,8):
        p.put('pipe',12,y)
    for i,y in enumerate((4,7)):
        lines.append(f'motor{i} = Motor @(9,{y},rot 1)')
        p.put('long-handed-inserter',7,y-1,'W')
        p.put('inserter',7,y,'W')
        p.put('long-handed-inserter',11,y-1,'W')
        p.put('pipe',11,y)
        for x in (7,11):
            p.pole(x,y+1)

    # Steel and batteries share the inner right belt. Frames exit over it.
    p.col(18,0,1)
    p.col(20,0,1)
    p.row(18,18,2)
    p.row(20,20,2,'W')
    p.col(19,2,13)
    p.pole(15,0)
    for i,y in enumerate((5,9,13)):
        lines.append(f'bench{i} = Assembler<entity=assembling-machine-2,recipe=flying-robot-frame> @(16,{y})')
        p.put('inserter',14,y+1,'W')
        p.put('inserter',18,y,'E')
        p.put('long-handed-inserter',18,y-1,'W')
        p.pole(14,y-1)
        p.pole(18,y+1)
    p.col(20,4,11)
    p.row(20,21,12)
    p.col(22,11,12,'N')
    p.row(22,26,10)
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
    Path('kw_frames.fk').write_text(HEADER+'module Frames box (0,0) (26,14) {\n  '+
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
