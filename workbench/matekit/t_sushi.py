"""In the game: a closed sushi road (a four-way junction, arms with turns and dead ends). Does it keep going round,
and does every item get to every arm? Followed item by item, at four fillings of the belts."""
import collections, sys, lab
from beltfam import *
def net():
    N = Net().add('j', junction())
    for i, s in enumerate('nesw'):
        N.mate(f'j.{s}', f'r{s}', FAMILIES['sushi'][0](length=6 + 2 * i), 'i').mate(f'r{s}.o', f't{s}', road_turn(), 'a').mate(f't{s}.b', f'q{s}', FAMILIES['sushi'][0](length=5), 'i').mate(f'q{s}.o', f'e{s}', road_end(), 'a')
    assert not N.kisses()[1]; return N
def read(names):
    o = lab.lua(f'''local o={{}}; for _,n in ipairs{{{",".join(f'"{n}"' for n in names)}}} do local s=game.surfaces[n]; for _,e in pairs(s.find_entities_filtered{{type={{"transport-belt","splitter","underground-belt"}}}}) do
 for l=1,e.get_max_transport_line_index() do for _,q in pairs(e.get_transport_line(l).get_detailed_contents()) do o[#o+1]=n.."|"..q.unique_id.."|"..q.stack.name.."|"..math.floor(e.position.x).."|"..math.floor(e.position.y).."|"..string.format("%.2f",q.position) end end end end rcon.print("I\\n"..table.concat(o,"\\n"))''')
    d = collections.defaultdict(dict)
    for l in o.split('\n')[1:]: n, u, i, x, y, p = l.split('|'); d[n][u] = (i, (int(x), int(y)), p)
    return d
if __name__ == '__main__':
    N = net(); m, _ = lab.whole(N); lab.clear(); arm = {c: s for s in 'nesw' for k in 'tqe' for c in N.mods[k + s].cells}
    g = None; names = []; cells = [c for c in m.cells if m.cells[c][0] == 'belt']; mix = sorted(MIX)
    for full in (1, 2, 3, 4):
        s = f'sushi{full * 25}#'; names.append(s); r = lab.lay(m, s, [(c, l, mix[(k + l) % 3], full) for k, c in enumerate(cells) for l in (1, 2)])
        print(s, 'laid', r, '; joins same as model:', lab.links(m, s) == lab.model_links(m))
    seen = {n: collections.defaultdict(set) for n in names}; still = collections.defaultdict(list); first = prev = read(names)
    for _ in range(20):
        lab.play('9s'); now = read(names)
        for n in names:
            for u, (i, c, p) in now[n].items():
                if c in arm: seen[n][u].add(arm[c])
            still[n].append(sum(prev[n].get(u) == v for u, v in now[n].items()) / len(now[n]))
        prev = now
    for n in names:
        a = collections.Counter(len(seen[n][u]) for u in now[n]); t = len(now[n]); by = collections.Counter((arm[c], i) for i, c, _ in now[n].values() if c in arm)
        print(f'{n:9} {t} items, none lost: {len(first[n]) == t}; standing still over the last 9 s: {still[n][-1]:.0%}; items seen in 4/3/2/1/0 arms after 3 min: {[a[k] for k in (4,3,2,1,0)]}; every item type in every arm: {all(by[s, i] for s in "nesw" for i in mix)}')
