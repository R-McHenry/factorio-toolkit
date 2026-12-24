"""The picture: found factories drawn from their layouts, one colour per kind of work, each module named by what it makes."""
import json, re, sys, os
from book import BOOK
KIND = {'science': '#c8453b', 'parts': '#d08a2e', 'electronics': '#3f8f5f', 'metal': '#7a6fb0', 'ore and coal': '#8a6d52', 'fluids and gas': '#2f7fa8'}
def kind(rec, mac):
    if 'science' in rec: return 'science'
    if 'electronics' in mac: return 'electronics'
    if any(w in mac for w in ('crusher', 'sorting')) or 'coke' in rec or 'coal' in rec: return 'ore and coal'
    if any(w in mac for w in ('furnace', 'casting', 'smelt')): return 'metal'
    if any(w in mac for w in ('electroly', 'boiler', 'liquif', 'chem', 'refin')): return 'fluids and gas'
    return 'electronics' if any(w in rec for w in ('circuit', 'cable')) else 'parts'
def draw(name, s, title):
    B = []; P = []; box = None; mods = []; src = dict(re.findall(r'^(m\d+) = M_(\w+)_\d+ @', open(name + '.fk').read(), re.M)); o = []; T = []
    for l in open(name + '.fkp'):
        m = re.match(r'area box (-?\d+),(-?\d+),(-?\d+),(-?\d+)', l)
        if m: box = [int(v) for v in m.groups()]
        m = re.match(r'inst (\S+) module origin (-?\d+),(-?\d+) rot (\d) box (-?\d+),(-?\d+),(-?\d+),(-?\d+)', l)
        if m and re.fullmatch(r'm\d+', m[1]):
            x, y, k, a, b, c, d = map(int, m.groups()[1:]); q = []
            for u, v in ((a, b), (c, d)):
                for _ in range(k): u, v = -v, u
                q.append((u + x, v + y))
            mods.append((min(q[0][0], q[1][0]), min(q[0][1], q[1][1]), max(q[0][0], q[1][0]), max(q[0][1], q[1][1]), m[1]))
        m = re.match(r'e \S+ (\S+) (-?\d+),(-?\d+) ?(.*)', l)
        if m: (B if 'belt' in m[1] or 'pipe' in m[1] else P).append((m[1], int(m[2]), int(m[3]), m[4]))
    W, H = (box[2] + 1) * s, (box[3] + 1) * s
    for a, b, c, d, n in mods: o.append(f'<rect x="{a*s}" y="{b*s+34}" width="{(c-a+1)*s}" height="{(d-b+1)*s}" fill="#eef2f7" stroke="#9fb0c4" stroke-width="1"/>')
    D = {'N': (0, -1), 'E': (1, 0), 'S': (0, 1), 'W': (-1, 0)}
    for n, x, y, r in B:
        X, Y = (x + .5) * s, (y + .5) * s + 34
        if 'pipe' in n: o.append(f'<rect x="{X-s*.27:.1f}" y="{Y-s*.27:.1f}" width="{s*.54:.1f}" height="{s*.54:.1f}" fill="{"#4aa3cf" if n == "pipe" else "#1d5f80"}"/>'); continue
        dx, dy = D.get((r.split() or ['N'])[0], (0, -1)); c = '#6b7480' if 'under' not in n else '#1f2937'
        o.append(f'<path d="M{X-dx*s*.5:.1f} {Y-dy*s*.5:.1f}L{X+dx*s*.5:.1f} {Y+dy*s*.5:.1f}" stroke="{c}" stroke-width="{s*.42:.1f}"/>')
    mac = 0
    for n, x, y, r in P:
        q = re.search(r'recipe=([\w-]+)', r)
        if q and q[1] in BOOK: b = BOOK[q[1]]; mac += 1; o.append(f'<rect x="{(x-b.w//2)*s+1}" y="{(y-b.h//2)*s+35}" width="{b.w*s-2}" height="{b.h*s-2}" rx="3" fill="{KIND[kind(q[1], n)]}"/>')
        elif 'pole' in n: o.append(f'<circle cx="{(x+.5)*s}" cy="{(y+.5)*s+34}" r="{s*.28:.1f}" fill="#7c4a1e"/>')
        elif 'inserter' in n: o.append(f'<rect x="{(x+.25)*s}" y="{(y+.25)*s+34}" width="{s*.5}" height="{s*.5}" fill="#e2b93b"/>')
    for a, b, c, d, n in mods:
        w = re.sub(r'^(angels|bob)_', '', src.get(n, '')).replace('logistic_science_pack', 'green science').replace('automation_science_pack', 'red science').split('_')
        L = ['']
        for q in w: L[-1:] = [L[-1] + ' ' + q] if len(L[-1]) + len(q) < 12 else [L[-1], q]
        L = [q.strip() for q in L if q.strip()]; X = (a + c + 1) / 2 * s; Y = (b + d + 1) / 2 * s + 34 - (len(L) - 1) * 4.5 + 3
        for i, q in enumerate(L): o.append(f'<text x="{X:.0f}" y="{Y + 9 * i:.0f}" text-anchor="middle" font-size="9" font-weight="600" fill="#12161c" stroke="#fff" stroke-width="2.6" paint-order="stroke">{q}</text>')
    print(name, len(mods), 'modules', mac, 'machines'); return f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H+40}" style="vertical-align:top;margin:0 30px 16px 0" font-family="sans-serif"><text x="2" y="20" font-size="17" font-weight="600" fill="#1b1f24">{title}</text><rect x="0" y="34" width="{W}" height="{H}" fill="none" stroke="#d5dbe3"/>{"".join(o)}</svg>'
key = ' '.join(f'<span style="display:inline-block;width:13px;height:13px;background:{c};margin:0 5px 0 16px"></span>{n}' for n, c in {**KIND, 'belt': '#6b7480', 'pipe': '#4aa3cf'}.items())
if __name__ == '__main__':
    open('factories.html', 'w').write('<body style="margin:16px;background:#fff;width:max-content;font:15px sans-serif;color:#1b1f24">' + f'<div style="margin:0 0 12px -16px">{key}</div>' + '<div>' + draw('out/red', 11, 'Red science from raw ore: 12 a minute') + draw('out/g2', 11, 'Green science from raw ore: 15 a minute') + '</div><div>' + draw('out/r3', 11, 'Green science without the usual copper ore: other recipes, 15 a minute') + '</div>')
