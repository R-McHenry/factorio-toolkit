"""Trains a minute through one joint of the wall (after junction/t_ceiling.py): highway ends in loops, a side road opens into two tracks and a
loop 26 tiles from the joint. Every train always wants another side, drawn at random; `along` makes going on along the highway that much likelier.
python3.12 t_joint.py [along]"""

import sys, time, random, statistics as st, collections
import game
WAYS = {}
from junctions import *
WATCH = '''local N={} for k,v in pairs(defines.train_state) do N[v]=k end; local o={}
for _,J in ipairs(JOBS) do local s=game.surfaces[J.name]; local h=J.half
 local ts=game.train_manager.get_trains{surface=s.name}; table.sort(ts,function(a,b) return a.id<b.id end)
 local inn,stood,nop,hurt,still=0,0,0,0,0; local cur,at,wt={},{},{}; for i=1,#J.ways do at[i]=0; wt[i]=0 end
 for i,t in ipairs(ts) do local c=0; local z=N[t.state]; if #t.carriages~=3 then hurt=hurt+1 end
  for _,w in ipairs(t.carriages) do local p=w.position; local x,y=p.x-1,p.y-1; if math.abs(x)<h and math.abs(y)<h then c=c+1 end; if w.health<w.max_health then hurt=hurt+1 end
   if math.abs(x)<J.far and math.abs(y)<J.far then for k,g in ipairs(J.ways) do local a=(p.x-g[1])*g[3]+(p.y-g[2])*g[4]; local b=(p.x-g[1])*g[4]-(p.y-g[2])*g[3]
    if a<0 and a>-J.n and math.abs(b)<1 then at[k]=1; if t.speed==0 then wt[k]=1 end end end end end
  if c>0 then inn=inn+1; if z=="wait_signal" then stood=stood+1 end end; if z=="no_path" or z=="no_schedule" or z=="destination_full" then nop=nop+1 end
  if t.speed==0 then still=still+1 end; cur[i]=t.schedule.current end
 local a,b=0,0; for i=1,#J.ways do a=a+at[i]; b=b+wt[i] end
 o[#o+1]=J.name..";"..inn..";"..stood..";"..nop..";"..hurt..";"..still..";"..a..";"..b..";"..table.concat(cur,",") end return table.concat(o,"|")'''
ALONG_W = [1]
def lists(ports, trains, seed, n=80):
    """For each train the side it starts on (it waits there to go in) and the sides it then drives to, over and over."""
    r = random.Random(seed); out = []
    for i in range(trains):
        a = ports[i % len(ports)]; seq = [a]
        while len(seq) < n or seq[-1] == a or (seq[-1], a) not in WAYS[tuple(ports)] and len(seq) < 400:
            o = [b for b in ports if (seq[-1], b) in WAYS[tuple(ports)]]; seq.append(r.choices(o, [ALONG_W[0] if {seq[-1], b} == set('WE') else 1 for b in o])[0])
        out.append((a, seq[1:] + [a]))                              # ends on the side it began, so the round closes
    return out
def always(turn):
    """Every train makes the same turn at every pass: 1 left, 2 straight on, 3 right. Only for four sides. (Side a is entered
    from side a; the train that left by side b comes back in by side b.)"""
    def plan(ports, trains, seed):
        out = []
        for i in range(trains): a = i % 4; out.append((ports[a], [ports[(a + turn * x) % 4] for x in range(1, 5)]))
        return out
    return plan
def ways_in(m): return [(*x, (P.h + 8) % 16) for P in m.ports.values() for x in P.inns]
def run(rows, copies=4, minutes=6, warm=3, make=None, every=3, quiet=False, plan=lists):
    """rows: (label, junction maker, trains, stretch, circuit maker or None). -> {label: [per copy]}"""
    game.clear(); go, jobs, tag, bad = [], [], {}, []
    for v, (nm, mk, trains, n, circ) in enumerate(rows):
        m = mk(); half = round(max(abs(q.out[0] - 1) for q in m.ports.values())); ports = [p for p in 'NESW' if p in m.ports]
        WAYS[tuple(ports)] = {tuple(x) for x in routes(m)}; T, starts = (circ or loops)(m, trains, n)
        for c in range(copies):
            s = f'run#{v}c{c}'; r = game.build(T, s); bad += [r] if r != 'ok' else []; ls = plan(ports, trains, c); tag[s] = (nm, c, ls)
            free = {a: list(starts[a]) for a in ports}; go.append(game.runners(s, [(free[a].pop(0), q) for a, q in ls]))
            W = ','.join('{%g,%g,%d,%d}' % (x, y, *{0: (0, -1), 4: (1, 0), 8: (0, 1), 12: (-1, 0)}[h]) for x, y, h in ways_in(m))
            jobs.append(f'{{name="{s}",half={half},far={half+2*n+2},n={2*n},ways={{{W}}}}}')
        k, w = game.governs(T, s); bad += w
    game.lua('JOBS={' + ','.join(jobs) + '} rcon.print("ok")')
    for i in range(0, len(go), 2): game.lua(' '.join(go[i:i+2]) + 'rcon.print("ok")', 'go')
    game.play(f'{warm}m'); seen = game.watch(WATCH, minutes * 60, every); look = {s: [] for s in tag}
    for _, o in seen:
        for x in o.split('|'): s, *f = x.split(';'); look[s].append(([int(y) for y in f[:7]], [int(y) for y in f[7].split(',')]))
    assert not any(x[0][2] for l in look.values() for x in l), 'a train had no path or a full stop: the run says nothing'
    span = (seen[-1][0] - seen[0][0]) / 3600; got = collections.defaultdict(list)
    for s, l in look.items():
        nm, c, ls = tag[s]; n = 0; last = [0] * len(ls); W = sum(len(p.inns) for p in rows_ports(rows, nm))
        for t, (a, b) in enumerate(zip(l, l[1:])):
            for i, (x, y, q) in enumerate(zip(a[1], b[1], ls)):
                d = (y - x) % len(q[1]); n += d
                if d: last[i] = t + 1
        got[nm].append(dict(rate=n / span, inside=st.mean(x[0][0] for x in l), top=max(x[0][0] for x in l), stood=sum(x[0][1] for x in l), hurt=sum(x[0][3] for x in l), still=st.mean(x[0][4] for x in l) / len(ls),
            fed=st.mean(x[0][5] for x in l) / W, wait=st.mean(x[0][6] for x in l) / W, quiet=max(len(l) - 1 - x for x in last) * every))
    print(f'{copies} copies of each, {span:.1f} min measured after {warm} min; build {"ok" if not bad else bad[:3]}')
    for nm, *_ in rows:
        v = got[nm]; r = [x['rate'] for x in v]; a = lambda k: st.mean(x[k] for x in v)
        print(f'  {nm:34} trains/min {st.mean(r):5.1f} (sd {st.stdev(r) if len(r) > 1 else 0:.1f}, {min(r):.1f}-{max(r):.1f}); a way in has a train before it {a("fed"):4.0%}, one standing {a("wait"):4.0%}; inside {a("inside"):.2f}, most {max(x["top"] for x in v)}; stood inside {sum(x["stood"] for x in v)}, hurt {sum(x["hurt"] for x in v)}; trains standing {a("still"):.0%}', flush=True)
    return got
def rows_ports(rows, nm):
    if not hasattr(rows_ports, 'memo'): rows_ports.memo = {}
    if nm not in rows_ports.memo: rows_ports.memo[nm] = list(next(r for r in rows if r[0] == nm)[1]().ports.values())
    return rows_ports.memo[nm]

def loops(m, trains, n):
    """Roads just long enough that no two sides can both fill up, and a loop at each end."""
    k = max(6, -(-trains // len(m.ports)) + 1); N = Net().add('c', m); starts = {}
    for a, P in m.ports.items():
        at = f'c.{a}'
        if P.kind == 'single': N.mate(at, f'{a}s', straight1(6), 'W').mate(f'{a}s.E', f'{a}f', split(), 'W'); at = f'{a}f.E'
        for i in range(1, k + 1): N.mate(at, f'{a}{i}', straight2(n) if i < k else road_end(a, n), 'W'); at = f'{a}{i}.E'
        N.mate(at, f'{a}0', balloon(), 'W')
    T = N.finish(); return T, {a: [(*(q := T.net.port(f'{a}{i}.W')).out, q.h) for i in range(1, k + 1)] for a in m.ports}
def made(places, turns, ends='WE'):
    import wall
    def make():
        m = __import__('lifted').lifted_raw() if places == 'lifted' else wall.joint_raw(places, ends, turns); m = signalled(m); m.ports = {(k if k in 'WE' else k[0]): p for k, p in m.ports.items()}; return m
    return make
import wall
NO = wall.NEAR + wall.FAR + wall.ALONG; T = ((0, 'S'),); X = lambda d: ((0, 'S'), (d, 'N')) if d >= 0 else ((0, 'N'), (-d, 'S'))
KINDS = {'T, far turns under the near track': ('lifted', NO), 'T, every turn': (T, NO), 'T, near turns': (T, wall.NEAR + wall.ALONG), 'T, far turns': (T, wall.FAR + wall.ALONG), 'T, in near, out far': (T, ('WS', 'SW') + wall.ALONG),
  'cross, every turn and over': (X(0), wall.ALL), 'cross, every turn': (X(0), NO), 'cross, near and over': (X(0), wall.NEAR + wall.ALONG + wall.OVER), 'cross, near turns': (X(0), wall.NEAR + wall.ALONG), 'cross, over only': (X(0), wall.ALONG + wall.OVER),
  '4 apart, every turn': (X(4), NO), '8 apart, every turn': (X(8), NO), '12 apart, every turn': (X(12), NO), '16 apart, every turn': (X(16), NO), '22 apart, every turn and over': (X(22), wall.ALL), '24 apart, every turn': (X(24), NO)}
if __name__ == '__main__':
    import json, junctions
    ALONG_W[0] = float(sys.argv[1]) if len(sys.argv) > 1 else 1; names = sys.argv[2:] or list(KINDS); out = {}
    for i in range(0, len(names), 3):
        rows = [(n, made(*KINDS[n]), 40, 14, None) for n in names[i:i + 3]]; got = run(rows, copies=2, minutes=5, warm=2)
        for n, mk, *_ in rows:
            m = mk(); Y = junctions.yard(m); P = Y.together(m.inner); xs = [q for p in m.ports.values() for q in (p.out, p.inn)]; v = got[n]
            print('ROW', json.dumps(dict(joint=n, along=ALONG_W[0], wide=max(x for x, _ in xs) - min(x for x, _ in xs), high=max(y for _, y in xs) - min(y for _, y in xs), routes=len(Y.routes), pairs=len(Y.pairs), track_allows=len(Y.most), together=len(P), both_lanes=('E', 'W') in [(a[0], b[0]) for a, b in P if {a, b} == {'WE', 'EW'}],
                signals=len(m.inner), track=round(sum(p.length for p in m.pieces.values())), a_minute=round(st.mean(x['rate'] for x in v), 1), sd=round(st.stdev([x['rate'] for x in v]), 1))), flush=True)
