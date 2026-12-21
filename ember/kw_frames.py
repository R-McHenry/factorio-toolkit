"""Local belted flight line. Generate with python kw_frames.py, add --test for Oracle."""
from collections import Counter
from pathlib import Path
import sys
from fk.api import Oracle, asks, elaborate, force, read_layout, standing_layout
from make_kilnway import build
from spine_build import Parts

ORIGIN = (201, 91)
INPUTS = (
    ('engines','engine-unit',10),
    ('boards','electronic-circuit',9),
    ('oil','lubricant',3),
    ('steel','steel-plate',1),
    ('cells','battery',2),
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
    lines.append('port frames: out flying-robot-frame @(14,31,e)')

    # Engines and boards enter on the right. The green belt runs all the
    # way through both production steps, with no split or return loop.
    p.col(10,0,6)
    p.col(9,0,13)
    p.under(9,14,17)
    p.col(9,18,28)
    for y in range(7):
        p.put('pipe',3,y)
    for i,y in enumerate((3,6)):
        lines.append(f'motor{i} = Motor @(6,{y},rot 3)')
        p.put('long-handed-inserter',8,y-1,'E')
        p.put('inserter',8,y,'E')
        p.put('long-handed-inserter',4,y-1,'E')
        p.put('pipe',4,y)
        for x in (4,8):p.pole(x,y+1)

    # Give batteries and steel separate lanes. Shift both input belts one
    # tile right below the lubricant head, then cross under the quarry run.
    p.row(1,1,0,'W')
    p.col(0,0,0)
    p.row(0,0,1)
    p.col(2,0,0)
    p.row(2,2,1,'W')
    p.col(1,1,9)
    p.col(2,2,8)
    for x,y in [(3,9),(2,10)]:
        p.row(x-1,x-1,y)
        p.col(x,y,13)
        p.under(x,14,17)
        p.col(x,18,27 if x==2 else 28)
    for y in (0,13,19):p.pole(4,y)

    # The three frame benches sit directly below the electric engines.
    # Their output occupies the same column once engine demand has ended.
    for i,y in enumerate((22,25,28)):
        lines.append(f'bench{i} = Assembler<entity=assembling-machine-2,recipe=flying-robot-frame> @(6,{y})')
        p.put('long-handed-inserter',4,y-1,'W')
        p.put('inserter',4,y,'W')
        p.put('long-handed-inserter',8,y-1,'W')
        p.put('inserter',8,y,'E')
        for x in (4,8):p.pole(x,y+1)
    p.col(10,21,30)
    p.row(10,14,31)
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
    Path('kw_frames.fk').write_text(HEADER+'module Frames box (0,0) (14,31) {\n  '+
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
        if rate<6.5:
            a = o.reading(None)
            print([(e.piece.xy(a.layout.node),a.seen[k].doing,a.seen[k].holds)
                   for k,e in a.layout.entities.items() if 'assembling' in e.name])
            raise AssertionError('Under 6.5 frames/min')

if __name__=='__main__':
    force(research='none')
    frames()
    if '--test' in sys.argv:
        test()
