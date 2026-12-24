"""The fullest cases of t_ceiling.py for a long time: does any train stand still for good?
`python3.12 t_long.py minutes layout:trains:stretch[:wide] ...` (run in parts of five minutes; a train counts as going on
each time it reaches the next side on its list)"""
import sys, time
import game, t_ceiling
from t_ceiling import *
def long(rows, minutes, part=5, every=5):
    game.clear(); jobs, tag, go = [], {}, []
    for v, (nm, mk, trains, n, circ) in enumerate(rows):
        m = mk(); half = round(max(abs(q.out[0] - 1) for q in m.ports.values())); ports = [p for p in 'NESW' if p in m.ports]; T, starts = (circ or loops)(m, trains, n); s = f'run#{v}'
        assert game.build(T, s) == 'ok'; ls = lists(ports, trains, 99); tag[s] = nm; free = {a: list(starts[a]) for a in ports}; go.append(game.runners(s, [(free[a].pop(0), q) for a, q in ls]))
        jobs.append(f'{{name="{s}",half={half},far=0,n=0,ways={{}}}}')
    game.lua('JOBS={' + ','.join(jobs) + '} rcon.print("ok")')
    for g in go: game.lua(g + 'rcon.print("ok")', 'go')
    last, gap, count, seen, rate, base = {}, {}, {}, {}, {}, None
    for p in range(-(-minutes // part)):
        t0 = time.time()
        for tick, o in game.watch(WATCH, part * 60, every):
            base = base if base is not None else tick
            for x in o.split('|'):
                s, *f = x.split(';'); assert f[2] == '0' and f[3] == '0', ('no path, a full stop, or hurt', x[:80])
                for i, c in enumerate(f[7].split(',')):
                    k = s, i
                    if seen.get(k) != c:
                        if k in seen: count[k] = count.get(k, 0) + 1; gap[k] = max(gap.get(k, 0), tick - last[k])
                        seen[k] = c; last[k] = tick
        out = []
        for s, nm in tag.items():
            ks = [k for k in seen if k[0] == s]; tot = sum(count.get(k, 0) for k in ks); out.append(f'{nm}: {tot} passes, fewest by one train {min(count.get(k, 0) for k in ks)}, longest wait for one pass {max(gap.get(k, 0) for k in ks)/3600:.1f} min, longest now under way {max(tick - last[k] for k in ks)/3600:.1f} min')
        print(f'{(tick - base)/3600:.0f} min ({time.time()-t0:.0f} s): ' + '; '.join(out), flush=True)
if __name__ == '__main__':
    L = layouts(); a = sys.argv[1:]
    long([(f'{nm}, {N} trains', L[nm], int(N), int(n), wide(r[0]) if r else None) for nm, N, n, *r in (x.split(':') for x in a[1:])], int(a[0]))
