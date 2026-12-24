"""Every pair of routes of a junction: can both be driven at once? By the model (as it is without inside signals, with
them, and the most the track allows), then in the game: two trains let go on the same tick, one before each entry, each
pair on a surface of its own. `python3.12 t_pairs.py [layout name ...]`"""
import sys, time, collections, itertools
import game, model
from junctions import *
WATCH = '''local N={} for k,v in pairs(defines.train_state) do N[v]=k end; local o={}
for _,s in pairs(game.surfaces) do local h=tonumber(s.name:match("^pair(%d+)#")); if h then
 local ts=game.train_manager.get_trains{surface=s.name}; table.sort(ts,function(a,b) return a.id<b.id end); local r={}
 for i,t in ipairs(ts) do local n,first,hurt=0,false,0; for k,c in ipairs(t.carriages) do local p=c.position; local inn=math.abs(p.x-1)<h and math.abs(p.y-1)<h; if inn then n=n+1 end
   if inn and (k==1 or k==#t.carriages) then first=true end; if c.health<c.max_health then hurt=1 end end
  r[i]=N[t.state]..","..n..","..#t.carriages..","..hurt..","..math.floor(math.abs(t.speed)*216) end
 local gap=99; if #ts==2 then for _,a in pairs(ts[1].carriages) do for _,b in pairs(ts[2].carriages) do local dx,dy=a.position.x-b.position.x,a.position.y-b.position.y; gap=math.min(gap,math.sqrt(dx*dx+dy*dy)) end end end
 o[#o+1]=s.name..";"..table.concat(r,";")..";"..string.format("%.1f",gap) end end return table.concat(o,"|")'''
def test(nm, make, secs=30):
    m = make(); Y = yard(m); R = Y.routes; half = round(max(abs(q.out[0] - 1) for q in m.ports.values()))
    one, now, most = Y.together(()), Y.together(m.inner), Y.most; big = any(P.kind == 'quad' for P in m.ports.values()); T = (field4 if big else field)(m).finish(); goal = lambda r: r[len(r) // 2:]; game.clear(); todo = []; bad = []
    for i, (a, b) in enumerate(Y.pairs):
        s = f'pair{half}#{i}'; r = game.build(T, s)
        if r != 'ok': bad.append(r)
        ja, jb = R[a][0], R[b][0]
        if ja == jb: v = {0: (0, 1), 4: (-1, 0), 8: (0, -1), 12: (1, 0)}[jb[2]]; jb = (jb[0] + 28 * v[0], jb[1] + 28 * v[1], jb[2])
        todo.append(game.put(s, [(ja, goal(a)), (jb, goal(b))]))
    if m.inner: n, w = game.governs(T, s); bad += w
    D = game.drives(T, game_copy(T), R); bad += [f'route {n} runs elsewhere' for n in R if {k for k in D[n] if k in m.pieces} != Y.track[n]]
    game.lua(' '.join(todo) + 'rcon.print("ok")', 'put')
    seen = game.watch(WATCH, secs, 0.5); res = {}
    for i, p in enumerate(Y.pairs):
        rows = [next(x for x in o.split('|') if x.startswith(f'pair{half}#{i};')).split(';') for _, o in seen]
        t = [[x.split(',') for x in r[1:3]] for r in rows]; W = 'wait_signal'
        res[p] = dict(nopath=any(x[0] in ('no_path', 'no_schedule') for y in t for x in y), hurt=any(x[2] != '3' or x[3] != '0' for y in t for x in y),
            held=any(x[0] == W for y in t for x in y), inside=max(sum(x[0] == W and x[1] != '0' and x[4] == '0' for x in y) for y in t),
            both=sum(all(x[1] != '0' for x in y) for y in t), through=all(x[1] == '0' for x in t[-1]) and all(any(y[k][1] != '0' for y in t) for k in (0, 1)), gap=min(float(r[3]) for r in rows))
    v = res.values(); assert not any(x['nopath'] for x in v), 'a train had no path: the run says nothing'
    ran = {p for p, x in res.items() if x['both'] and not x['held']}
    print(f'{nm}: {len(R)} routes, {len(Y.pairs)} pairs; at once: one block {len(one)}, with its {len(m.inner)} inside signals {len(now)}, the track allows {len(most)}\n'
          f'   game, {len(Y.pairs)} pairs of trains, {len(seen)} looks in {secs} s: both inside and neither held up {len(ran)}, the same pairs as the model: {ran == now}'
          f'; both got through {sum(x["through"] for x in v)}; hurt {sum(x["hurt"] for x in v)}; stood inside {sum(x["inside"] > 0 for x in v)}'
          f'; nearest two carriages {min(x["gap"] for x in v)} ({"/".join(min(res, key=lambda p: res[p]["gap"]))}); build {"ok" if not bad else bad[:3]}')
    if most - now: print('   short of what the track allows:', ' '.join('/'.join(p) for p in sorted(most - now)))
    if ran != now: print('   model only', sorted(now - ran)[:9], 'game only', sorted(ran - now)[:9])
    return res
def game_copy(T): game.build(T, 'paths#'); return 'paths#'
if __name__ == '__main__':
    L = layouts()
    for nm in sys.argv[1:] or [n for n in L if 'wide one' not in n]: t = time.time(); test(nm, L[nm]); print(f'   ({time.time()-t:.0f} s)', flush=True)
