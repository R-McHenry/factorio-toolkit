"""One yardstick for whole train networks: the same station sites, the same traffic, the same count.

A *scene* is a field with station sites on it, half of them A (loading) and half B (unloading). A network serves a scene
when each site has a station whose stop stands within REACH tiles of it (each way), with the site's id as the stop's name.
A station that can be entered from two sides may have two stops of one name; it is one station and takes one train.

Traffic: a train stands LOAD ticks at a station, then drives to a free station of the other kind, drawn at random by the
sites' weights. The bench books the stations itself, one train each (free again
once that train is 45 tiles away), so no layout gains by short trips and no lock-up
comes from the bookings: any train that stands still for good is the network's own doing.

  S = scene(12); T = my_network(S).finish(); check(S, T)
  rows = run([(S, T, trains, seed), ...])        # needs a planner: python3.12 -m fk sim start --kickoff --folder ./gamefolder
"""
import random, math, collections, statistics as st, sys
import game
REACH, LOAD, SPACE = 48, 300, 96
Site = collections.namedtuple('Site', 'id kind x y weight')
Scene = collections.namedtuple('Scene', 'name w h sites lakes')
def scene(n, rough=False, seed=1):
    """`n` sites. Even: a grid, SPACE apart, A and B in turn. Rough: the same number on a field of the same size, thrown at
    random at least 56 apart, a few of them three times as busy, and lakes that no rail may touch."""
    rows = max(1, round(math.sqrt(n * 3 / 4))); 
    while n % rows: rows -= 1
    cols = n // rows; w, h = cols * SPACE, rows * SPACE; R = random.Random(seed * 1009 + n)
    if not rough:
        s = [Site(f'{"AB"[(r + c) % 2]}{r}_{c}', 'AB'[(r + c) % 2], SPACE * c + SPACE // 2, SPACE * r + SPACE // 2, 1) for r in range(rows) for c in range(cols)]
        return Scene(f'even{n}', w, h, s, [])
    while True:
        lakes = []
        for _ in range(max(1, n // 8)):
            a, b = R.randrange(40, 97, 2), R.randrange(40, 97, 2); x, y = R.randrange(0, w - a, 2), R.randrange(0, h - b, 2); lakes.append((x, y, x + a, y + b))
        pts = []
        for _ in range(4000):
            p = (R.randrange(16, w - 16, 2), R.randrange(16, h - 16, 2))
            if all(math.dist(p, q) >= 56 for q in pts) and not any(x0 - 12 < p[0] < x1 + 12 and y0 - 12 < p[1] < y1 + 12 for x0, y0, x1, y1 in lakes): pts.append(p)
            if len(pts) == n: break
        if len(pts) == n: break
    kinds = ['A', 'B'] * (n // 2); R.shuffle(kinds); busy = set(R.sample(range(n), max(1, n // 6)))
    return Scene(f'rough{n}s{seed}', w, h, [Site(f'{k}{i}', k, *p, 3 if i in busy else 1) for i, (k, p) in enumerate(zip(kinds, pts))], lakes)
def check(S, T):
    """Does the track serve the scene? Raises with what is wrong."""
    at = collections.defaultdict(list); [at[s.name].append(s.pos) for _, s in T.stops]; bad = []
    for s in S.sites:
        if s.id not in at: bad.append(f'no station for {s.id}')
        for x, y in at.pop(s.id, []):
            if abs(x - s.x) > REACH or abs(y - s.y) > REACH: bad.append(f'{s.id} stands at {x:g},{y:g}, its site is {s.x},{s.y}')
    bad += [f'{n} is no site' for n in at]
    for p in T.pieces.values():
        for x0, y0, x1, y1 in S.lakes:
            if any(x0 < q[0] < x1 and y0 < q[1] < y1 for q in (p.a, p.b)): bad.append(f'rail in a lake at {p.x:g},{p.y:g}')
    if bad: raise ValueError('; '.join(bad[:8]))
def cost(T):
    """What the network takes: tiles of track, rails, signals (all, chain), ramps, supports, and the box it fills."""
    P = T.pieces.values(); xs = [p.x for p in P]; ys = [p.y for p in P]
    return dict(track=round(sum(p.length for p in P)), rails=len(T.pieces), signals=len(T.signals), chain=sum(k == 'chain' for k in T.signals.values()),
                raised=sum(p.name.startswith('elevated-') for p in P), ramps=sum(p.name == 'rail-ramp' for p in P), supports=len(T.supports), box=(round(max(xs) - min(xs)), round(max(ys) - min(ys))))
TICK = '''local W={[defines.train_state.wait_station]=true}; local o={}
for sf,B in pairs(BENCH or {}) do local run,sig,full=0,0,0
 for i,t in ipairs(B.trains) do local r=B.at[i]
  if t.valid then
   local c=t.carriages[1].position; if math.abs(c.x-r.x)+math.abs(c.y-r.y)>0.5 then r.x,r.y,r.moved=c.x,c.y,game.tick end
   if r.from and math.abs(c.x-r.sx)+math.abs(c.y-r.sy)>=45 then B.free[r.from]=true; r.from=nil end
   if t.state==defines.train_state.no_path then r.nopath=(r.nopath or 0)+1 end
   if t.state==defines.train_state.wait_signal then sig=sig+1; r.sig=r.sig+1; local g=t.signal; if g then local k=g.position.x..','..g.position.y; B.hold[k]=(B.hold[k] or 0)+1 end end
   if W[t.state] and t.station and r.to and t.station.backer_name==r.to then
     if r.from then B.free[r.from]=true; r.from=nil end
     if not r.here then r.here=game.tick; B.trips=B.trips+1; B.time=B.time+(game.tick-r.left); B.long=math.max(B.long,game.tick-r.left) end
     if game.tick-r.here>=''' + str(LOAD) + ''' then local L,w={},0; for _,q in ipairs(B.sites) do if q[2]~=r.kind and B.free[q[1]] then w=w+q[3]; L[#L+1]={q,w} end end
      if w>0 then local d=B.rnd()*w; local g; for _,e in ipairs(L) do if d<=e[2] then g=e[1] break end end
       B.free[g[1]]=false; r.from,r.to,r.kind,r.here,r.left,r.sx,r.sy=r.to,g[1],g[2],nil,game.tick,c.x,c.y; r.moved=game.tick
       t.schedule={current=1,records={{station=g[1],wait_conditions={{type="time",ticks=9999999,compare_type="and"}}}}} else full=full+1 end end
   else run=run+1 end end end
 o[#o+1]=sf.."|"..B.trips.."|"..B.time.."|"..B.long.."|"..run.."|"..sig.."|"..full end
return table.concat(o,";")'''
def start(S, T, name, trains, seed):
    """Lua: `trains` trains in stations drawn by the seed, and the bench's book for this surface."""
    R = random.Random(seed * 7919 + trains); ids = [s.id for s in S.sites]; first = R.sample(ids, trains); V = {0: (0, 1), 4: (-1, 0), 8: (0, -1), 12: (1, 0)}
    stops = {}; [stops.setdefault(s.name, s) for _, s in T.stops]; kind = {s.id: s.kind for s in S.sites}
    rows = ','.join('{%g,%g,%d,%d,%d,"%s","%s"}' % (*stops[i].at[:2], *V[stops[i].d], stops[i].d, i, kind[i]) for i in first)
    sites = ','.join('{"%s","%s",%g}' % (s.id, s.kind, s.weight) for s in S.sites)
    return f'''do BENCH=BENCH or {{}}; local s=game.surfaces["{name}"]; local B={{hold={{}},trains={{}},at={{}},free={{}},trips=0,time=0,long=0,sites={{{sites}}},rnd=game.create_random_generator({seed * 99991 + 7})}}
for _,q in ipairs(B.sites) do B.free[q[1]]=true end; for _,e in pairs(s.find_entities_filtered{{type="train-stop"}}) do e.trains_limit=nil end
for i,p in ipairs{{{rows}}} do local l={{}}; for k,n in ipairs{{"locomotive","cargo-wagon","locomotive"}} do local o=4+7*(k-1); l[k]=s.create_entity{{name=n,position={{p[1]+o*p[3],p[2]+o*p[4]}},direction=k==3 and (p[5]+8)%16 or p[5],force="player"}} end
 if not (l[1] and l[2] and l[3]) or #l[1].train.carriages~=3 then error("no room for a train at "..p[6]) end; for _,k in pairs{{1,3}} do l[k].insert{{name="nuclear-fuel",count=3}} end
 B.trains[i]=l[1].train; B.at[i]={{to=p[6],kind=p[7],left=game.tick,x=0,y=0,moved=game.tick,sig=0}}; B.free[p[6]]=false
 l[1].train.schedule={{current=1,records={{{{station=p[6],wait_conditions={{{{type="time",ticks=9999999,compare_type="and"}}}}}}}}}} end
for _,t in ipairs(B.trains) do t.manual_mode=false end; BENCH["{name}"]=B end '''
def run(rows, warm=2, minutes=8, every=1, quiet=False):
    """Drive every row (scene, track, trains, seed) at once, each on a surface of its own. -> a dict a row: trips a minute after
    the warm-up, seconds a trip (from leaving to arriving) and the longest, the share of driving trains held at a signal,
    trains with nowhere free to go, trains that found no path, and trains that have stood on the road for 3 minutes at the end."""
    game.clear(); game.lua('BENCH={} rcon.print("ok")'); names = []
    for i, (S, T, n, seed) in enumerate(rows):
        assert n < len(S.sites), 'as many trains as stations'; nm = f'{S.name}-{n}#{i}'; names.append(nm); o = game.build(T, nm)
        if o != 'ok': raise RuntimeError(f'{nm}: {o}')
        game.lua(start(S, T, nm, n, seed) + 'rcon.print("ok")')
    Z = game.watch(TICK, (warm + minutes) * 60, every); look = lambda s: {q.split('|')[0]: list(map(float, q.split('|')[1:])) for q in s.split(';')}
    t0, t1 = Z[0][0], Z[-1][0]; a = next(k for k, z in enumerate(Z) if z[0] - t0 >= warm * 3600); A, B = look(Z[a][1]), look(Z[-1][1]); mid = [look(z[1]) for z in Z[a:]]
    E = game.lua('local o={} for n,B in pairs(BENCH) do local s,p=0,0; for i,t in ipairs(B.trains) do local r=B.at[i]; if r.nopath then p=p+1 end; if not r.here and game.tick-r.moved>=10800 then s=s+1 end end o[#o+1]=n.."|"..s.."|"..p end rcon.print(table.concat(o,";"))')
    E = {q.split('|')[0]: tuple(map(int, q.split('|')[1:])) for q in E.split(';')}; out = []; span = (t1 - Z[a][0]) / 3600
    for (S, T, n, seed), nm in zip(rows, names):
        trips = B[nm][0] - A[nm][0]; drive = sum(m[nm][3] for m in mid) or 1; c = cost(T)
        r = dict(scene=S.name, trains=n, seed=seed, trips=round(trips / span, 2), secs=round((B[nm][1] - A[nm][1]) / 60 / max(1, trips), 1), longest=round(B[nm][2] / 60), held=round(sum(m[nm][4] for m in mid) / drive, 3),
                 idle=round(st.mean(m[nm][5] for m in mid), 2), stuck=E[nm][0], nopath=E[nm][1], per1000=round(1000 * trips / span / c['track'], 2)); out.append(r)
        if not quiet: print(r, flush=True)
    return out
def best(make, S, trains, seeds=(1, 2, 3), **kw):
    """The busiest number of trains for one network on one scene: means over the seeds."""
    T = make(S); T = T.finish() if hasattr(T, 'finish') else T; check(S, T); R = run([(S, T, n, s) for n in trains for s in seeds], quiet=True, **kw); print(S.name, cost(T))
    for n in trains:
        q = [r for r in R if r['trains'] == n]; m = lambda k: st.mean(r[k] for r in q)
        print(f"  {n:3} trains: {m('trips'):6.2f} trips a minute (sd {st.stdev([r['trips'] for r in q]) if len(q) > 1 else 0:.2f}), {m('per1000'):5.2f} per 1000 tiles of track, {m('secs'):5.1f} s a trip, held {m('held'):.0%}, idle {m('idle'):.1f}, stuck {sum(r['stuck'] for r in q)}, no path {sum(r['nopath'] for r in q)}", flush=True)
    return R
def holds(T, name=None, top=12):
    """Where trains were held in the last run (added in the bricks folder; changes no number): [(seconds, module left, module entered)]."""
    o = game.lua('for n,B in pairs(BENCH) do local o={} for k,c in pairs(B.hold) do o[#o+1]=k..","..c end rcon.print(n.."|"..table.concat(o,";")) end')
    at = {T.stand(j)[:2]: j for j in T.signals}; own = collections.defaultdict(list); n = collections.Counter()
    for k, p in T.pieces.items(): own[p.a].append(T.owner[k]); own[p.b].append(T.owner[k])
    from kit import back
    for l in o.split('\n'):
        nm, _, q = l.partition('|')
        if name and not nm.startswith(name): continue
        for e in filter(None, q.split(';')):
            x, y, c = map(float, e.split(',')); j = at[x, y]; n[(own[j] or ['?'])[0], (own[back(j)] or ['?'])[0]] += int(c)
    return n.most_common(top)
if __name__ == '__main__':
    import nets                                  # a try: railkit's hybrid of six stations, sites put where its stations stand
    T = nets.hybrid(3).finish(); S0 = [Site(n, n[0], *s.pos, 1) for n, s in T.stops]
    for (n, s) in T.stops: s.name = n
    S = Scene('hybrid6', 0, 0, S0, []); best(lambda _: T, S, [1, 2, 3, 4, 5], seeds=(1, 2))
