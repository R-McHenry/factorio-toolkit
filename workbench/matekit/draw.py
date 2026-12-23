"""Draw belt nets as SVG: a tile per belt with its arrow, a colour per item, a dashed line at every kiss."""
from beltfam import *
COL = {'iron-plate': '#6f8fae', 'copper-plate': '#d07a3f', 'steel-plate': '#7d7f86', 'electronic-circuit': '#3f9b57', 'automation-science-pack': '#d0453e', 'logistic-science-pack': '#46a653', 'chemical-science-pack': '#3f8fd0', 'military-science-pack': '#4a4f58'}
def svg(N, title, s=15):
    import lab; m, op = lab.whole(N); given = {}
    for r, e in op.items():
        for c, way, it in e.cells():
            if way == 'in': given[c] = ((e.side + 2) % 4, it)
    sushi = any(e.face is SUSHI for M in N.mods.values() for e in M.edges.values()); on = None if sushi else m.flow(given)
    x0, y0, x1, y1 = m.box; w, h = max((x1 - x0 + 3) * s, 9.5 * len(title)), (y1 - y0 + 3) * s + 30; X = lambda x: (x - x0 + 1) * s; Y = lambda y: (y - y0 + 1) * s + 30
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:.0f}" height="{h:.0f}"><text x="{s}" y="20" font-family="sans-serif" font-size="15" font-weight="600" fill="#1b1f24">{title}</text>']
    for c, (k, d) in m.cells.items():
        l, r = [COL[sorted(v)[0]] if v else '#ddd' for v in on[c]] if on else ('#c9a23a', '#c9a23a')
        q = '' if k != 'split' else 'stroke="#1b1f24" stroke-width="1.6"'
        o.append(f'<g transform="translate({X(c[0]) + s/2:.1f},{Y(c[1]) + s/2:.1f}) rotate({d * 90})" opacity="{.45 if k in ("in", "out") else 1}"><rect x="{-s/2+.5}" y="{-s/2+.5}" width="{s/2-.5}" height="{s-1}" fill="{l}"/><rect x="0" y="{-s/2+.5}" width="{s/2-.5}" height="{s-1}" fill="{r}"/><rect x="{-s/2+.8}" y="{-s/2+.8}" width="{s-1.6}" height="{s-1.6}" fill="none" {q}/><path d="M-3.2 2 L0 -2.6 L3.2 2" fill="none" stroke="#fff" stroke-width="1.7"/></g>')
    for a, _ in N.kisses()[0]:
        e = N.edge(a); (px, py), sd = pose(N.mods[a.split('.')[0]], a.split('.')[1]); u = STEP[(sd + 1) % 4]; L = e.face.width + 2.2
        o.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#111" stroke-width="2" stroke-dasharray="4 3"/>' % (X(px / 2 - u[0] * L / 2), Y(py / 2 - u[1] * L / 2), X(px / 2 + u[0] * L / 2), Y(py / 2 + u[1] * L / 2)))
    return ''.join(o) + '</svg>'
if __name__ == '__main__':
    F = FAMILIES['bus4']; A = Net().add('s', F[0](length=4)).mate('s.o', 'p', split(BUS4), 'i')
    A.add('m', merge(BUS4), 2, 60, 13); print(join(A, 'p.o', 'm.i'))
    B = Net().add('s', FAMILIES['science'][0](length=5)).mate('s.o', 'p', split(SCIENCE), 'i').mate('p.o', 'r', FAMILIES['science'][4](by=5, after=3, before=2), 'i')
    from t_sushi import net
    open('belts.html', 'w').write('<body style="margin:14px;background:#fff"><p style="font:15px sans-serif;color:#1b1f24">Dashes: where two modules kiss. Outlined tiles: splitters. Pale tiles: undergrounds.</p>' + svg(A, 'Four-belt bus: split, a sidestep sized to fit the gap, and a merge') + '<br>' + svg(B, 'Science: red and green on one belt, blue and black on the next') + '<br>' + svg(net(), 'Sushi road: a four-way junction with turns and dead ends') + '</body>')
