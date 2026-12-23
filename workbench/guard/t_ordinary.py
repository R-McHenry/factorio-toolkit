"""Ordinary running from the stations: the game alone, the guard, and no waiting on the link. Same seeds, same length.
  python3.12 t_ordinary.py [trains] [copies] [minutes]"""
import sys, statistics as st, time
import nets, model, game, wire, rules, near
n, copies, mins = (list(map(int, sys.argv[1:])) + [4, 10, 20][len(sys.argv)-1:])
t0 = time.time(); H = nets.hybrid(3).finish(); N = nets.hybrid(3, hold=False).finish(); game.clear(); ARMS = {'none': H, 'guard': H, 'through': N}
for i in range(copies):
    with game.batch():
        for a, T in ARMS.items():
            game.build(T, f'{a}#{i}', rules.STARTS[n], (30, 300), i + 1); wire.meter(T, f'{a}#{i}')
            if a == 'guard': wire.booking(T, f'{a}#{i}', 'AB')
FUEL = open(game.HERE + '/stat.lua').read()
def fuel():
    d = {}
    for l in game.lua(FUEL, 'stat').split('\n')[1:]: k = l.split('|')[0]; d[k] = d.get(k, 0) + float(l.split('|')[4])
    return d
game.play(f'{mins-1}m'); A = wire.snap(); game.play('1m'); B = wire.snap(); F = fuel()
assert not any(z[0] == 'no_path' for S in (A, B) for v in S.values() for z in v[3]), 'no path'; assert all(v[2] for v in B.values()), 'a meter has no power'
print(f'{n} trains, {copies} copies of each, {mins} minutes, waits at a stop 0.5 to 5 s')
for a in ARMS:
    t = [B[f'{a}#{i}'][0] for i in range(copies)]; f = [F[f'{a}#{i}'] for i in range(copies)]
    print(f'  {a:8} trips a copy {st.mean(t):6.1f} (sd {st.stdev(t):.1f}, {min(t)} to {max(t)});  fuel {st.mean(f):5.0f} MJ (sd {st.stdev(f):.0f});  locked up {sum(len(near.still(A[f"{a}#{i}"][3], B[f"{a}#{i}"][3])) == n for i in range(copies))};  ticks with two trains counted at a stop {sum(B[f"{a}#{i}"][1] for i in range(copies))}')
for a in ('guard', 'through'):
    d = [B[f'{a}#{i}'][0] - B[f'none#{i}'][0] for i in range(copies)]; m = st.mean(B[f'none#{i}'][0] for i in range(copies)); se = st.stdev(d) / copies ** .5
    print(f'  {a} less none, same seed: {st.mean(d):+.1f} trips ({100*st.mean(d)/m:+.1f}%), standard error {se:.1f} ({100*se/m:.1f}%)')
print(f'  {time.time()-t0:.0f} s')
