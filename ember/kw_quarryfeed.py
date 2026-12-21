"""Stone and brick from the eastern quarry to production science.

Add the copper link from the old quarry (64,-14) to (69,-18) on paste.
The brick pickup uses the standing pole at (69,7).
"""
from pathlib import Path
import re

from fk.api import Catalog, force, read_layout
from sb_site import load_site
from spine_build import Parts
from spine_check import verify


def build():
    force(research='none')
    p = Parts()
    # Keep the four brick kilns on their original coal + stone supply.
    # A fifth drill allows all four to run at 18.75 brick/min apiece.
    p.put('electric-mining-drill', 66, -19, 'E')
    p.col(68, -19, -17)
    # Dedicated raw stone for rails. 4 x 30/min versus 90/min required.
    for y in range(-16, -6, 3):
        p.put('electric-mining-drill', 70, y, 'E')
    for x, y in [(69,-18), (73,-13), (73,-8)]:
        p.pole(x, y)
    p.col(72, -16, -2)
    p.row(72, 80, -1)
    # Tap downstream of all four westbound kiln outputs, before the stock chest.
    for x in (68, 69):
        p.put('fast-inserter', x, 9, 'N')
    p.row(68, 79, 10)
    # Run alongside the furnace stacks, then below the refinery pipes.
    # Cross the fuel and ore lines with independent underground pairs.
    for x, first, turn, bend, end in [(81,-1,108,160,106), (80,10,109,161,107)]:
        p.col(x, first, 24)
        p.under(x, 25, 27)
        p.col(x, 28, 97)
        p.under(x, 98, 100)
        p.col(x, 101, turn-1)
        p.row(x, bend-1, turn)
        p.col(bend, end+1, turn, 'N')
        p.row(bend, 180, end)
    p.save('kw_quarryfeed')


def check():
    cat = Catalog.load()
    layout = read_layout('kw_quarryfeed.fkp')
    _, site = load_site('kw_defend132')
    cells = {(x,y):n for x,y,n in site}
    for stem, kind, pos, _, _, foot in verify(expansion=True):
        for xy in foot:
            cells[xy] = kind
    quarry = read_layout('rangequarry.fkp')
    for e in quarry.entities.values():
        for xy in quarry.cells(cat, e):
            cells[xy] = e.name
    ports = {xy for xy,n in cells.items() if n=='roboport'}
    blocked = set()
    stone = set()
    for line in Path('ember2survey.txt').read_text().splitlines():
        if line.startswith('resource stone '):
            stone.update((int(x),int(y)) for x,y in re.findall(r'(-?\d+),(-?\d+)=', line))
        if line.startswith('blocked '):
            for x,y,n in re.findall(r'(-?\d+),(-?\d+)(?:\+(\d+))?', line):
                blocked.update((int(x)+i,int(y)) for i in range(int(n or 1)))
    belts = {}
    poles = {(64,-14),(69,7)}
    assert all(cells[q]=='small-electric-pole' for q in poles)
    for e in layout.entities.values():
        x,y = layout.xy(e)
        for q in layout.cells(cat,e):
            assert q not in cells and q not in blocked, (q,cells.get(q))
            assert any(max(abs(a-q[0]),abs(b-q[1])) <= 55 for a,b in ports), ('outside construction', q)
            cells[q] = e.name
        if e.name=='electric-mining-drill':
            assert sum((x+i,y+j) in stone for i in range(-2,3) for j in range(-2,3)) >= 10, (x,y)
        if e.name=='small-electric-pole':
            poles.add((x,y))
        if e.name.endswith('belt'):
            belts[x,y] = (e.piece.dir(layout.node) or 0, dict(e.attrs).get('ug'))
    live = {(69,-18),(69,7)}
    for _ in poles:
        for w in layout.wires:
            if w.colour=='copper':
                pair = {layout.xy(layout.entities[k]) for k in [w.a,w.b]}
                if pair & live:
                    live.update(pair)
    assert poles-{(64,-14)} <= live
    for e in layout.entities.values():
        if e.name in ('fast-inserter','electric-mining-drill'):
            assert any(abs(i-x)<=2 and abs(j-y)<=2 for x,y in layout.cells(cat,e) for i,j in live), e
    # Trace each outlet and account for every belt, including the kiln feeder.
    for q, end in [((68,-19),(68,-16)), ((72,-16),(181,106)), ((68,10),(181,107))]:
        while q != end:
            d, ug = belts.pop(q)
            dx,dy = ((0,-1),(1,0),(0,1),(-1,0))[d//4]
            jump = 2 if ug=='in' else 1
            q = (q[0]+dx*jump, q[1]+dy*jump)
            if jump==2:
                assert belts[q]==(d,'out')
    assert not belts, belts
    print('Quarry link checked against the stone survey, field, spine, power and belt paths.')



def lab():
    """Measure the two far-end deliveries on the surveyed ore, with power and coal."""
    from types import SimpleNamespace
    from fk.api import Oracle
    site = read_layout('kw_quarryfeed.fkp')
    quarry = read_layout('rangequarry.fkp')
    more = [site.entity(k,e.name,*quarry.xy(e),quarry.dir(e),e.attrs)
            for k,e in quarry.entities.items()]
    more.append(site.entity('fixture/fuel','steel-chest',62,4))
    for y in (106,107):
        more.append(site.entity(f'fixture/arm{y}','fast-inserter',181,y,12))
        more.append(site.entity(f'fixture/bin{y}','steel-chest',182,y))
    vein = next(line for line in Path('ember2survey.txt').read_text().splitlines()
                if line.startswith('resource stone '))
    ore = {(int(x),int(y)):int(n) for x,y,n in re.findall(r'(-?\d+),(-?\d+)=(\d+)',vein)
           if 57<=int(x)<=75 and -24<=int(y)<0}
    with Oracle(name='kw-quarry', research='none') as o:
        o.paste(site.with_entities(add=more), terrain=SimpleNamespace(resources={'stone':ore}))
        o._send("""local s=game.get_surface('oracle')
        s.find_entity('steel-chest',{62.5,4.5}).insert{name='coal',count=200}""")
        def totals():
            return tuple(map(int,o._send("""local s=game.get_surface('oracle')
            rcon.print(s.find_entity('steel-chest',{182.5,106.5}).get_item_count('stone')..' '..
                       s.find_entity('steel-chest',{182.5,107.5}).get_item_count('stone-brick'))""").split()))
        o.advance(3*3600)
        start = totals()
        o.advance(2*3600)
        stone, brick = ((n-m)/2 for n,m in zip(totals(),start))
        print('Delivered stone and brick per minute:',stone,brick)
        assert stone>=90 and brick>=60


if __name__=='__main__':
    import sys
    build()
    check()
    if '--lab' in sys.argv:
        lab()
