"""In the game: the sushi road as the toolkit compiled it (a .fkp), at half and at three-quarter filling. Every item is
followed: does the road keep moving, and does every item type get to every arm?"""
import collections, re, sys, lab
from mate import Module
from beltfam import MIX
from t_sushi import read
from fk.facts.catalog import Catalog
CAT = Catalog.load()
def load(path):
    m = Module('compiled')
    for l in open(path):
        q = re.match(r'e (\S+) (transport-belt|splitter) (-?\d+),(-?\d+)(?: ([NESW])\b)?', l)
        if not q: continue
        x, y, h = int(q[3]), int(q[4]), 'NESW'.index(q[5] or 'N')
        if q[2] == 'transport-belt': m.cells[x, y] = ('belt', h)
        else:
            a, b = CAT.cells('splitter', (x, y), h * 4)            # the file names one half: the toolkit says which
            for c, d in ((a, b), (b, a)): m.cells[c] = ('split', h); m.pair[c] = d
    return m
if __name__ == '__main__':
    m = load(sys.argv[1]); lab.clear(); mix = sorted(MIX); names = ['c50#', 'c75#']
    J = lambda c: -2 <= c[0] <= 7 and -2 <= c[1] <= 7
    arm = {c: 'n' if c[1] < -2 else 's' if c[1] > 7 else 'w' if c[0] < -2 else 'e' for c in m.cells if not J(c)}
    belts = sorted(c for c in m.cells if m.cells[c][0] == 'belt'); print(len(belts), 'belts,', len(m.pair) // 2, 'splitters')
    for n, full in zip(names, (2, 3)):
        r = lab.lay(m, n, [(c, l, mix[(k + l) % 3], full) for k, c in enumerate(belts) for l in (1, 2)])
        print(n, 'laid', r, '; joins same as model:', lab.links(m, n) == lab.model_links(m))
    t0 = int(lab.lua('rcon.print(game.tick)').split()[-1]); seen = {n: collections.defaultdict(set) for n in names}; first = prev = read(names)
    for _ in range(14):
        lab.play('9s'); now = read(names)
        for n in names:
            for u, (i, c, p) in now[n].items():
                if c in arm: seen[n][u].add(arm[c])
        still = {n: sum(prev[n].get(u) == v for u, v in now[n].items()) / len(now[n]) for n in names}; prev = now
    t = int(lab.lua('rcon.print(game.tick)').split()[-1]) - t0; print('game time that passed:', round(t / 60), 's'); assert t > 0
    for n in names:
        a = collections.Counter(len(seen[n][u]) for u in now[n]); by = {(s, now[n][u][0]) for u in now[n] for s in seen[n][u]}
        print(n, len(now[n]), 'items, none lost:', len(first[n]) == len(now[n]), f'; standing still over the last 9 s: {still[n]:.0%}; seen in 4/3/2/1/0 arms: {[a[k] for k in (4,3,2,1,0)]}; every type reached every arm: {all((s, i) in by for s in "nesw" for i in mix)}')
