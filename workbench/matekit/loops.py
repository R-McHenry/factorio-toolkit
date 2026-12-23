"""How many separate loops are there on a road? Follows the belts of a compiled layout. A splitter joins what meets at it."""
import sys, collections
from t_compiled_sushi import load
def loops(m):
    par = {c: c for c in m.cells}
    def f(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    for a, b in m.pair.items(): par[f(a)] = f(b)
    for c, src in m.links().items():
        for a, _ in src: par[f(a)] = f(c)
    g = collections.Counter(f(c) for c in m.cells); return sorted(g.values(), reverse=True)
if __name__ == '__main__':
    for p in sys.argv[1:]:
        m = load(p); print(p.split('/')[-1], len(m.cells), 'tiles,', len(m.pair) // 2, 'splitters; separate loops:', loops(m))
