"""What could pass at most if no two routes ever crossed? Trains come in line at every way in, first come first served,
each bound for a side picked at random; in one slot a way in sends one train and a way out takes one. Only trains for the
same way out hold each other up. -> the share of slots a way in is used. No game needed.
(Two tracks each way: left from the inner track, right from the outer, straight on from either and out on the same one.)"""
import random
def one(sides, T=200000, seed=1):
    r = random.Random(seed); pick = lambda a: r.choice([b for b in range(sides) if b != a]); want = [pick(a) for a in range(sides)]; done = 0
    for _ in range(T):
        out = {}
        for a in range(sides): out.setdefault(want[a], []).append(a)
        for l in out.values(): a = r.choice(l); done += 1; want[a] = pick(a)
    return done / T / sides
def two(T=200000, seed=1, room=6):
    """Four sides, a road of two tracks: trains are sorted onto the tracks as they come, at most `room` waiting on each; the
    next in line waits until there is room on its track."""
    r = random.Random(seed); q = {(a, i): [] for a in range(4) for i in (0, 1)}; nxt = [r.choice((1, 2, 3)) for _ in range(4)]; done = 0
    for _ in range(T):
        for a in range(4):
            for _ in range(2 * room):
                t = nxt[a]; i = {1: 0, 3: 1, 2: 0 if len(q[a, 0]) <= len(q[a, 1]) else 1}[t]
                if len(q[a, i]) >= room: break
                q[a, i].append(t); nxt[a] = r.choice((1, 2, 3))
        out = {}
        for (a, i), l in q.items():
            if l: out.setdefault(((a + l[0]) % 4, i), []).append((a, i))
        for l in out.values(): q[r.choice(l)].pop(0); done += 1
    return done / T / 8
if __name__ == '__main__': print(f'one track each way: 3 sides {one(3):.2f}, 4 sides {one(4):.2f}; two tracks, 4 sides {two():.2f}')
