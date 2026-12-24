"""Every pair of ways through a junction of the toolkit, driven in the game by two trains let go on one tick: at once, or one
after the other, as the design says? python3.12 pairs.py 'Branches' 'Branches<len=36, south=21>' 'Forks' ..."""
import sys, itertools, time
import game
from fk.rail import lay as L
import bridge
ARM = '  l{0} = Single<n=19> @x.{0}\n  s{0} = Station<name="{0}"> @l{0}.{1}\n'
ROAD = '  r{0} = Straight<n=12> @x.{0} by {1}\n  p{0} = Split @r{0}.{2} by road\n  s{0} = Station<name="{0}"> @p{0}.line\n'
LOOK = '''local o={} for _,s in pairs(game.surfaces) do local i=s.name:match("^p(%%d+)#"); if i then local ts=game.train_manager.get_trains{surface=s.name}; table.sort(ts,function(a,b) return a.id<b.id end); local r={}
 for _,t in ipairs(ts) do local n,hurt=0,0; for _,c in ipairs(t.carriages) do local p=c.position; if p.x>%g and p.x<%g and p.y>%g and p.y<%g then n=n+1 end; if c.health<c.max_health then hurt=1 end end
  r[#r+1]=n..","..math.floor(math.abs(t.speed)*216)..","..hurt..","..(t.state==defines.train_state.no_path and 1 or 0)..","..#t.carriages end
 o[#o+1]=i..":"..table.concat(r,";") end end return table.concat(o,"|")'''
def test(what):
    road = what.startswith('Branches'); t0 = time.time()
    src = f'import Branches, Forks, Straight, Split, Single, Station from "rail.fk"\nbox (-300, -200) (300, 200)\nx = {what} @(0, 0)\n'
    for a, b, c in (('w', 'e', 'w'), ('e', 'w', 'e')): src += (ROAD if road else '  l{0} = Single<n=19> @x.{0} by {1}\n  s{0} = Station<name="{0}"> @l{0}.{2}\n').format(a, b, c)
    for a in 'ns': src += ARM.format(a, 'e')
    src = src.replace('\n  ', '\n').replace(' @x.n\n', ' @x.n by w\n').replace(' @x.s\n', ' @x.s by w\n')
    open('pair.fk', 'w').write(src); L._KEPT.clear(); real = L.design_junction; got = []
    L.design_junction = lambda *a: got.append(real(*a)) or got[-1]
    try: d, r = bridge.make('pair.fk')
    finally: L.design_junction = real
    J = next(g for g in got if len(g.ways) == 12); model = {tuple(sorted(p)) for p in J.pairs}
    old = bridge.make; bridge.make = lambda f: (d, r); S, T = bridge.load('pair.fk', 'pair', False); bridge.make = old
    at = {n: s.at for n, s in T.stops}; a = d.instances['x'].area; x0, y0, x1, y1 = box(a, d.root)
    ways = sorted(J.ways); todo = [p for p in itertools.combinations(ways, 2) if p[0][0] != p[1][0]]; game.clear(); put = []; bad = []
    back = lambda j: j
    for i, (p, q) in enumerate(todo):
        o = game.build(T, f'p{i}#'); bad += [o] if o != 'ok' else []
        put.append(game.put(f'p{i}#', [(at[p[0]], p[2]), (at[q[0]], q[2])]))
    game.lua(' '.join(put) + ' rcon.print("ok")', 'put'); seen = game.watch(LOOK % (x0, x1, y0, y1), 30, 0.25); both = set(); hurt = nop = 0; came = set()
    for _, o in seen:
        for l in o.split('|'):
            i, v = l.split(':'); v = [list(map(int, x.split(','))) for x in v.split(';')]; p = tuple(sorted(todo[int(i)]))
            if v[0][0] and v[1][0] and v[0][1] and v[1][1]: both.add(p)
            for k in (0, 1):
                if v[k][0]: came.add((p, k))
            hurt += any(x[2] or x[4] != 3 for x in v); nop += any(x[3] for x in v)
    print(f'{what}: {len(todo)} pairs from two sides; the design says {len(model)} at once, the game {len(both)}, the same ones: {both == model}; never came in: {sorted({p for q in todo for p in [tuple(sorted(q))] for k in (0, 1) if (p, k) not in came})}; hurt {hurt}, no path {nop}, refused {bad[:2]} ({time.time()-t0:.0f} s)', flush=True)
    if both != model: print('   design only', sorted(model - both), '\n   game only', sorted(both - model))
def box(a, node):
    from fk.rail import ports as P
    c = P.cells_of(a, node); xs = [q[0] for q in c]; ys = [q[1] for q in c]; return min(xs), min(ys), max(xs) + 1, max(ys) + 1
if __name__ == '__main__':
    for w in sys.argv[1:]: test(w)
