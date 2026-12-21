"""Second eastern iron trunk. Run from ember with the FK checkout on PYTHONPATH.

Order after both original pit modules, with kw_yard_mill as its destination.
Join the first pole of each spur to the existing mine at the links in LINKS.
"""
from kw_shopreach import REACH
from pathlib import Path
from collections import Counter
import argparse
import re
from math import dist
from fk.api import Catalog, read_layout
from spine_build import Parts

LINKS = [[(273,-43), (279,-43), (285,-41), (291,-41)],
         [(300,-49), (305,-49), (308,-54)]]
STEP = {0:(0,-1), 4:(1,0), 8:(0,1), 12:(-1,0)}


def build():
    p = Parts()

    def west(x,y,pairs):
        for i in range(pairs):
            p.put('underground-belt',x,y,'W ug=in')
            p.put('underground-belt',x-5,y,'W ug=out')
            x -= 6

    def south(x,y,pairs):
        for i in range(pairs):
            p.under(x,y,y+5)
            y += 6

    for line in LINKS:
        for x,y in line[1:]:
            p.pole(x,y)
    # Northern row crosses both existing ore lines without taking from them.
    for x in range(283,299,3):
        p.put('electric-mining-drill',x,-67,'N')
    p.row(283,298,-69,'W')
    west(282,-69,2)
    p.row(270,270,-69,'W')
    p.col(269,-69,-64)
    p.under(269,-63,-58)
    p.col(269,-57,-56)
    p.under(269,-55,-50)
    p.col(269,-49,-47)
    p.row(269,269,-46,'W')
    # Gather the east edge and carry both lanes around the southwest bend.
    for y in range(-63,-50,3):
        p.put('electric-mining-drill',302,y,'E')
    for y in (-57,-54,-51):
        p.put('electric-mining-drill',306,y,'W')
    p.col(304,-63,-46)
    for x in range(275,300,3):
        p.put('electric-mining-drill',x,-47,'S')
    for x in (282,285,291,294):
        p.put('electric-mining-drill',x,-43,'N')
    p.row(269,304,-45,'W')
    p.put('splitter',268,-46,'W')
    west(267,-45,3)
    p.row(247,249,-45,'W')
    p.col(246,-45,-45)
    south(246,-44,7)
    p.row(246,246,-2,'W')
    west(245,-2,18)
    p.row(134,137,-2,'W')
    p.col(133,-2,-2)
    # Land mines at (133,2), (133,6) and a live pole at (133,21).
    south(133,-1,4)
    p.col(133,23,25)
    p.save('kw_ore2')


def check():
    cat = Catalog.load()
    existing, ports, poles = {}, set(), set()
    plan = Path('kilnway.plan').read_text()
    pastes = re.findall(r'paste (\w+)\.fkp @(-?\d+),(-?\d+)',plan)
    for name,a,b in set(pastes + [('kw_yard_mill','0','0')]):
        if name == 'kw_ore2':
            continue
        l = read_layout(name+'.fkp')
        for e in l.entities.values():
            for i,j in l.cells(cat,e):
                existing[i+int(a),j+int(b)] = name
            x,y = l.xy(e)
            if e.name == 'roboport':
                ports.add((x+int(a),y+int(b)))
            if e.name == 'small-electric-pole':
                poles.add((x+int(a),y+int(b)))
    reach = {REACH}
    for _ in ports:
        reach |= {p for p in ports if any(max(abs(p[i]-q[i]) for i in (0,1)) <= 50 for q in reach)}
    l = read_layout('kw_ore2.fkp')
    drills, cells = [], {}
    for e in l.entities.values():
        x,y = l.xy(e)
        d = l.dir(e) or 0
        assert any(-55 <= x-a < 55 and -55 <= y-b < 55 for a,b in reach), ('unreachable',x,y)
        for q in l.cells(cat,e):
            assert q not in existing, (q,existing.get(q))
            assert q not in cells, (q,e)
            cells[q] = e.name,d,dict(e.attrs).get('ug')
        if e.name == 'electric-mining-drill':
            drills.append((x,y,d))
    for line in LINKS:
        assert line[0] in poles
        for a,b in zip(line,line[1:]):
            assert dist(a,b) <= 7.5 and cells[b][0] == 'small-electric-pole'
            poles.add(b)
            print('wire @%d,%d small-electric-pole @%d,%d small-electric-pole copper' % (*a,*b))
    deposits = Path('gantryore.txt')
    if deposits.exists():
        raw = next(s for s in deposits.read_text().splitlines() if s.startswith('resource iron-ore '))
        ore = {(int(x),int(y)):int(a) for x,y,a in re.findall(r'(-?\d+),(-?\d+)=(\d+)',raw)}
        patches = [{(i,j) for i in range(x-2,x+3) for j in range(y-2,y+3)} & ore.keys()
                   for x,y,_ in drills]
        yields = [sum(ore[q] for q in area) for area in patches]
        print('Minimum surveyed ore per drill',min(yields),'distinct ore',sum(ore[q] for q in set.union(*patches)))
        assert min(yields) > 1000
    assert len(drills) == 27 and existing[133,26] == 'kw_yard_mill'
    lanes = Counter()
    for x,y,d in drills:
        assert any(max(abs(x-a),abs(y-b)) <= 3 for a,b in poles), ('power',x,y)
        dx,dy = STEP[d]
        p = x+dx*2,y+dy*2
        lanes['left' if d in (4,8) else 'right'] += 1
        seen = set()
        while p != (133,26):
            assert p in cells and p not in seen, (x,y,p)
            seen.add(p)
            name,rot,end = cells[p]
            if name == 'splitter':
                assert p in ((268,-46),(268,-45))
                p = 267,-45
                continue
            assert name in ('transport-belt','underground-belt')
            dx,dy = STEP[rot]
            length = 5 if end == 'in' else 1
            p = p[0]+dx*length,p[1]+dy*length
            if end == 'in':
                assert cells[p] == (name,rot,'out')
        assert (133,25) in seen
    assert max(lanes.values()) <= 15
    print('Drills per lane',lanes,'nominal ore/min',30*len(drills))
    print(Counter(e.name for e in l.entities.values()))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    if not parser.parse_args().check:
        build()
    check()
