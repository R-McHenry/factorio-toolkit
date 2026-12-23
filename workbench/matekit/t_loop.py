"""In the game: roads joined by intersections with no splitters. Every item is followed along its loop: how far does it
travel, does anything stand still, and which dead ends does it get to?
usage: t_loop.py FILE.fkp ...   (half full and completely full)"""
import collections, re, sys, lab
from beltfam import MIX
from t_compiled_sushi import load
from loops import loops
SECS = 5; LOOKS = 30
def read(names):
    o = lab.lua(f'''local o={{}}; for _,n in ipairs{{{",".join(f'"{n}"' for n in names)}}} do local s=game.surfaces[n]; for _,e in pairs(s.find_entities_filtered{{type={{"transport-belt","splitter"}}}}) do
 for l=1,e.get_max_transport_line_index() do for _,q in pairs(e.get_transport_line(l).get_detailed_contents()) do o[#o+1]=n.."|"..q.unique_id.."|"..(l%2).."|"..math.floor(e.position.x).."|"..math.floor(e.position.y).."|"..string.format("%.2f",q.position) end end end end rcon.print("I\\n"..table.concat(o,"\\n"))''')
    d = collections.defaultdict(dict)
    for l in o.split('\n')[1:]: n, u, lane, x, y, p = l.split('|'); d[n][u] = ('LR'[lane == '0'], (int(x), int(y)), p)
    return d
def near(m, tiles, steps):
    """The tiles within `steps` belts of `tiles`, up or down the road."""
    nb = collections.defaultdict(set)
    for c, src in m.links().items():
        for a, _ in src: nb[a].add(c); nb[c].add(a)
    got = set(tiles)
    for _ in range(steps): got |= {b for a in got for b in nb[a]}
    return got
if __name__ == '__main__':
    lab.clear(); mix = sorted(MIX); M = {}
    for p in sys.argv[1:]:
        m = load(p); ends = collections.defaultdict(set)
        for l in open(p):
            q = re.match(r'e (\w+)/c/\d+ transport-belt (-?\d+),(-?\d+)', l)
            if q and len({t for t in m.cells}) and q[1] not in ('nw',): ends[q[1]].add((int(q[2]), int(q[3])))
        at = {c: e for e, ts in ends.items() for c in near(m, ts, 4)}; belts = sorted(c for c in m.cells if m.cells[c][0] == 'belt')
        for full in (2, 4):
            n = f"{p.split('/')[-1][:-4]}-{full * 25}#"; M[n] = (m, at, len(ends))
            print(n, 'laid', lab.lay(m, n, [(c, l, mix[(k + l) % 3], full) for k, c in enumerate(belts) for l in (1, 2)]), '; joins same as model:', lab.links(m, n) == lab.model_links(m), '; loops', loops(m))
    names = list(M); seen = {n: collections.defaultdict(set) for n in names}; start = prev = read(names)
    for _ in range(LOOKS):
        lab.play(f'{SECS}s'); now = read(names)
        for n in names:
            for u, (_l, c, _p) in now[n].items():
                if c in M[n][1]: seen[n][u].add(M[n][1][c])
        last, prev = prev, now
    for n in names:
        a = collections.Counter(len(seen[n][u]) for u in now[n]); st = collections.Counter(now[n][u][0] for u in now[n] if last[n].get(u) == now[n][u])
        print(f'{n}: {len(now[n])} items, none lost: {len(start[n]) == len(now[n])}; standing still by lane: {dict(st)}; of {M[n][2]} dead ends, items reached: {dict(sorted(a.items(), reverse=True))}')
