"""Draw layouts as flat blueprints: one svg path a kind of thing. usage: draw.py IN.fkp OUT.svg [x0,y0,x1,y1] [--ship]"""
import re, sys, collections
from fk.layout.text import loads
from fk.facts.catalog import Catalog
CAT = Catalog.load()
KIND = [('railgun', 'rail'), ('rocket-turret', 'rocket'), ('gun-turret', 'gun'), ('thruster', 'thrust'), ('cargo-bay', 'bay'), ('wall', 'wall'), ('belt', 'belt'), ('splitter', 'belt'),
        ('inserter', 'hand'), ('pipe', 'pipe'), ('tank', 'pipe'), ('pump', 'pipe'), ('pole', 'pole'), ('substation', 'pole'), ('roboport', 'port'), ('furnace', 'melt'), ('foundry', 'melt'), ('drill', 'drill'),
        ('refinery', 'chem'), ('chemical', 'chem'), ('assembling', 'make'), ('silo', 'silo'), ('chest', 'chest'), ('lab', 'make')]
def kind(n): return next((k for s, k in KIND if s in n), 'other')
def main(f, out, box=None, ship=False):
    L = loads(open(f).read()); P = collections.defaultdict(list); n = collections.Counter(); ext = [9e9, 9e9, -9e9, -9e9]
    ks = L.entities if not callable(L.entities) else L.entities()
    for e in (ks.values() if isinstance(ks, dict) else ks):
        c = list(L.cells(CAT, e)); xs = [int(p[0]) for p in c]; ys = [int(p[1]) for p in c]; x0, y0, x1, y1 = min(xs), min(ys), max(xs) + 1, max(ys) + 1
        if box and (x1 < box[0] or y1 < box[1] or x0 > box[2] or y0 > box[3]): continue
        k = kind(e.name); n[e.name] += 1; ext = [min(ext[0], x0), min(ext[1], y0), max(ext[2], x1), max(ext[3], y1)]
        P[k].append((x0, y0, x1, y1))
    if ship: P['hub'].append((-4, -4, 4, 4))
    o = []
    for k, rs in P.items():
        g = {'belt': 0, 'wall': 0, 'pipe': .12, 'hand': .22, 'pole': .2}.get(k, .14)
        if k in ('belt', 'wall'):            # join cells of a row into one bar
            cells = {(x, y) for a, b, c, d in rs for x in range(a, c) for y in range(b, d)}; rs = []
            while cells:
                x, y = min(cells); w = h = 1
                while (x + w, y) in cells: w += 1
                while (x, y + h) in cells: h += 1
                if w >= h: h = 1
                else: w = 1
                cells -= {(x + i, y + j) for i in range(w) for j in range(h)}; rs.append((x, y, x + w, y + h))
            g = .16
        f1 = lambda v: re.sub(r'\.?0+$', '', f'{v:.2f}') or '0'
        o.append(f'<path class="{k}" d="' + ''.join(f'M{f1(a+g)} {f1(b+g)}h{f1(c-a-2*g)}v{f1(d-b-2*g)}h{f1(-(c-a-2*g))}z' for a, b, c, d in rs) + '"/>')
    x0, y0, x1, y1 = ext
    if ship: x0, y0, x1, y1 = -30, -34, 30, 29; o.insert(0, '<path class="floor" d="M-30 -34h60v63h-60z"/>')
    m = 1; open(out, 'w').write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x0-m} {y0-m} {x1-x0+2*m} {y1-y0+2*m}">' + ''.join(o) + '</svg>')
    print(out, [x0, y0, x1, y1], len(open(out).read()), dict(n.most_common(14)))
a = sys.argv; main(a[1], a[2], [int(v) for v in a[3].split(',')] if len(a) > 3 and ',' in a[3] else None, '--ship' in a)
