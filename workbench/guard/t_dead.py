"""The model's dead states themselves, laid in the game with the model's bookings and no guard.
Named apart: every station has its own name, so a train can only want the one it was given (as t_match.py does).
Shared: the stations are called A and B, as a player would have them, and a waiting train may choose again."""
import sys, random, collections, time
import rules, game, near, wire
t0 = time.time(); game.clear(); C = []
for n in (4, 5):
    R = rules.Rules(n); D = random.Random(8).sample(sorted(R.dead, key=str), 12)
    for i, s in enumerate(D):
        a = f'apart{n}#{i}'; game.place(rules.G.T, rules.G, a, s); C.append(a)
        b = f'shared{n}#{i}'; o = near.put(rules.G.T, rules.G, b, s, s[0], 'none', i); C.append(b); game.play(2)
        r = near.release(rules.G.T, b, o, 'none'); assert '0' not in r, (b, r)
seen = collections.defaultdict(dict)
for m in ('5s', '25s', '30s', '1m', '3m', '5m'):
    game.play(m); S = wire.snap()
    for c in C: seen[c][m] = S[c][3]
for k in ('apart4', 'shared4', 'apart5', 'shared5'):
    cs = [c for c in C if c.startswith(k)]; print(f'{k:8}', 'copies in which no train has moved since the first look, after 5 s and then', {m: sum(len(near.still(seen[c]["5s"], seen[c][m])) == len(seen[c][m]) for c in cs) for m in ('25s', '30s', '1m', '3m', '5m')}, 'of', len(cs))
    print('         copies in which nothing moved in the last 5 minutes', sum(len(near.still(seen[c]["3m"], seen[c]["5m"])) == len(seen[c]["5m"]) for c in cs))
print(f'{time.time()-t0:.0f} s')
