"""What if every site has two bays side by side? The same trees, each branch ending in a pair (same kind, so no way between the two is needed).
The pair is 14 tiles longer than a bay, so stops may stand 60 tiles from their sites here instead of 48: a side experiment, not a row of the table."""
import bench, autosignal, evens, tree, parts, arms, sys, draw
from kit import Stop
bench.REACH = 60
def make(name):
    n, f = evens.SHAPES[name]; S = bench.scene(n); m = f(); return pairs(m, S, name)
def pairs(m, S, name=""):
    tree.serve(m, S, least=19, strict=evens.STRICT.get(name, ())); stops = m.stops; m.stops = []
    for s in stops:                                                  # the bay as laid, from its stop back; a second one leaves it 24 + 14 tiles before the end
        m.stops.append(s); x, y, h = s.at; ux, uy = tree.turn(h // 4, 0, -1); a = (x - ux * 38, y - uy * 38, h); m.bay(m.run(a, 'LSR', True), 12, s.name + 'b')
    S2 = S._replace(name=S.name + 'x2', sites=[q for s in S.sites for q in (s, s._replace(id=s.id + 'b'))]); return S2, autosignal.compile(m)
if __name__ == '__main__':
    H = []; rows = []
    for a in sys.argv[1:]:
        n, t = a.rsplit(':', 1); S, T = make(n); print(n, autosignal.verify(T), bench.cost(T)); H.append(draw.svg(T, n, 2)); rows += arms.grid(S, {n + ', two bays a site': T}, tuple(map(int, t.split(','))), (1, 2))
    open('look.html', 'w').write('<body style="margin:0;background:#fff">' + ''.join(H) + '</body>')
    if rows and '--dry' not in sys.argv: arms.go('twins', rows)
