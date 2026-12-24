import json, re, sys
COL = {'automation-science-pack': '#c8453b', 'logistic-science-pack': '#3f9a4d', 'iron-gear-wheel': '#7d8794', 'inserter': '#d9a51f', 'transport-belt': '#b98a3a', 'electronic-circuit': '#5fae7b', 'copper-cable': '#d07b3f'}
def draw(f, s, title):
    B = []; P = []; box = None; mods = []
    for l in open(f):
        m = re.match(r'area box (-?\d+),(-?\d+),(-?\d+),(-?\d+)', l)
        if m: box = [int(v) for v in m.groups()]
        m = re.match(r'inst (\S+) module origin (-?\d+),(-?\d+) rot (\d) box (-?\d+),(-?\d+),(-?\d+),(-?\d+)', l)
        if m and re.fullmatch(r'm\d+', m[1]):
            x, y, k, a, b, c, d = map(int, m.groups()[1:]); q = []
            for u, v in ((a, b), (c, d)):
                for _ in range(k): u, v = -v, u
                q.append((u + x, v + y))
            mods.append((min(q[0][0], q[1][0]), min(q[0][1], q[1][1]), max(q[0][0], q[1][0]), max(q[0][1], q[1][1])))
        m = re.match(r'e \S+ (\S+) (-?\d+),(-?\d+) ?(.*)', l)
        if m: (B if 'belt' in m[1] else P).append((m[1], int(m[2]), int(m[3]), m[4]))
    W, H = (box[2] + 1) * s, (box[3] + 1) * s; o = []
    for a, b, c, d in mods: o.append(f'<rect x="{a*s}" y="{b*s+34}" width="{(c-a+1)*s}" height="{(d-b+1)*s}" fill="#eef2f7" stroke="#9fb0c4" stroke-width="{max(1, s/10):.1f}"/>')
    D = {'N': (0, -1), 'E': (1, 0), 'S': (0, 1), 'W': (-1, 0)}
    for n, x, y, r in B:
        dx, dy = D.get((r.split() or ['N'])[0], (0, -1)); c = '#5b6470' if 'under' not in n else '#1f2937'; X, Y = (x + .5) * s, (y + .5) * s + 34
        o.append(f'<path d="M{X-dx*s*.5:.1f} {Y-dy*s*.5:.1f}L{X+dx*s*.5:.1f} {Y+dy*s*.5:.1f}" stroke="{c}" stroke-width="{s*.42:.1f}"/>')
    for n, x, y, r in P:
        if 'assembling' in n: q = re.search(r'recipe=([\w-]+)', r)[1]; o.append(f'<rect x="{(x-1)*s+1}" y="{(y-1)*s+35}" width="{3*s-2}" height="{3*s-2}" rx="{s*.3:.1f}" fill="{COL[q]}"/>')
        elif 'pole' in n: o.append(f'<circle cx="{(x+.5)*s}" cy="{(y+.5)*s+34}" r="{s*.3:.1f}" fill="#7c4a1e"/>')
        elif 'inserter' in n: o.append(f'<rect x="{(x+.25)*s}" y="{(y+.25)*s+34}" width="{s*.5}" height="{s*.5}" fill="#e2b93b"/>')
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H+36}" style="vertical-align:top;margin-right:30px" font-family="sans-serif"><text x="2" y="20" font-size="18" font-weight="600" fill="#1b1f24">{title}</text><rect x="0" y="34" width="{W}" height="{H}" fill="#fff" stroke="#d5dbe3"/>' + ''.join(o) + '</svg>'
key = ' '.join(f'<span style="display:inline-block;width:13px;height:13px;background:{c};margin:0 5px 0 16px"></span>{n.replace("-", " ")}' for n, c in COL.items())
open('../factories.html', 'w').write('<body style="margin:16px;background:#fff;width:max-content;font:15px sans-serif;color:#1b1f24">' + f'<div style="margin:0 0 12px -16px">{key}</div>' + draw('both.fkp', 13, 'Red and green, found by the search from small modules') + draw('big_own.fkp', 6, 'Four times as much, from modules it wrote itself') + '</body>')
