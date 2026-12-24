"""A third kind of scene: factory blocks of different sizes, and the network has to fit round them.

A scene gives only the blocks (id, kind, width, height, weight). The network says where each one stands, as well as where the
rails run. So nothing is tuned to one layout: put the blocks in courses, round a trunk, or as you like.

  B = blocks(12, seed=1)                      # B.scene goes to bench.run / bench.best in place of a Scene
  where = {'A0': (x, y), ...}                 # the top left corner of each block, even numbers
  fits(B, where, T)                           # raises with what is wrong; -> dict(area=..., spare=...)

A station belongs to its block: the stop (named after it) stands within SIDE tiles of the block's edge, outside it. No rail comes
nearer than CLEAR tiles to any block. `spare` is the ground the whole field takes, box round blocks and rails, over the ground of the blocks
alone: 1.0 would be no room for rails at all. A layout that carries more by spreading out shows it here.
"""
import random, collections
from bench import Site, Scene
SIDE, CLEAR = 10, 2
Block = collections.namedtuple('Block', 'id kind w h weight'); Field = collections.namedtuple('Field', 'scene blocks')
def blocks(n, seed=1):
    """`n` blocks, half A and half B. Sides from 32 to 160 tiles, most of them middling, a few long and thin; one in six is three times as busy."""
    R = random.Random(seed * 2003 + n); kinds = ['A', 'B'] * (n // 2); R.shuffle(kinds); busy = set(R.sample(range(n), max(1, n // 6))); out = []
    for i, k in enumerate(kinds):
        w, h = (2 * round(R.triangular(16, 80, 32)) for _ in 'wh'); out.append(Block(f'{k}{i}', k, w, h, 3 if i in busy else 1))
    return Field(Scene(f'blocks{n}s{seed}', 0, 0, [Site(b.id, b.kind, 0, 0, b.weight) for b in out], []), out)
def fits(B, where, T):
    size = {b.id: b for b in B.blocks}; bad = [f'{i} is not placed' for i in size if i not in where]
    R = {i: (x, y, x + size[i].w, y + size[i].h) for i, (x, y) in where.items() if i in size}; L = list(R.items())
    bad += [f'{a} and {b} overlap' for k, (a, p) in enumerate(L) for b, q in L[k + 1:] if p[0] < q[2] and q[0] < p[2] and p[1] < q[3] and q[1] < p[3]]
    for p in T.pieces.values():
        for i, (x0, y0, x1, y1) in L:
            if any(x0 - CLEAR < x < x1 + CLEAR and y0 - CLEAR < y < y1 + CLEAR for x, y in (p.a[:2], p.b[:2], (p.x, p.y))): bad.append(f'rail in or against {i} at {p.x:g},{p.y:g}')
    seen = set()
    for _, s in T.stops:
        if s.name not in R: bad.append(f'{s.name} is no block'); continue
        x0, y0, x1, y1 = R[s.name]; x, y = s.pos; seen.add(s.name); d = max(x0 - x, x - x1, y0 - y, y - y1)
        if not 0 <= d <= SIDE: bad.append(f'the stop of {s.name} is {d:g} tiles from its block')
    bad += [f'no station for {i}' for i in R if i not in seen]
    if bad: raise ValueError('; '.join(bad[:8]))
    xs = [v for r in R.values() for v in (r[0], r[2])] + [p.x for p in T.pieces.values()]; ys = [v for r in R.values() for v in (r[1], r[3])] + [p.y for p in T.pieces.values()]
    area = (max(xs) - min(xs)) * (max(ys) - min(ys)); return dict(area=round(area), spare=round(area / sum(b.w * b.h for b in B.blocks), 2))
if __name__ == '__main__':
    for n in (6, 12, 24, 48):
        B = blocks(n); print(B.scene.name, sum(b.w * b.h for b in B.blocks), [(b.id, b.w, b.h, b.weight) for b in B.blocks][:6])
    import nets                                  # the checker itself: railkit's hybrid, a small block beside each stop, then one put on the rails
    T = nets.hybrid(3).finish(); own = {n: s for n, s in T.stops}
    for n, s in T.stops: s.name = n
    bl = [Block(n, n[0], 32, 32, 1) for n in own]; F = Field(None, bl); up = {n: s.pos for n, s in own.items()}
    w = {n: (2 * round(x / 2) + (4 if s.d != 12 else -36), 2 * round(y / 2) - 16) for (n, s), (x, y) in zip(own.items(), up.values())}
    for name, v in (('beside', w), ('on the rails', {**w, 'A0': (up['A0'][0] // 2 * 2 - 16, up['A0'][1] // 2 * 2 - 16)}), ('far off', {**w, 'A0': (2000, 2000)})):
        try: print(name, fits(F, v, T))
        except ValueError as e: print(name, '->', str(e)[:150])
