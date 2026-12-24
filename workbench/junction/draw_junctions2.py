"""junctions2.html (and junctions2.png by `shot.js junctions2.html`): two tracks each way, and raised track without crossings."""
import draw, collections
from junctions import *
RATE = {'54 wide': '40', '106 raised': '42', '90 raised': '42', '2x38 wide': '35', '2x42 wide': '65', '2x62 wide': '64', '2xT 38 wide': '56'}     # t_ceiling.py, random routes
def pic(nm, title, s=6.2):
    m = layouts()[nm + ' signalled'](); Y = yard(m); n = collections.Counter(p.name for p in m.pieces.values()); H = round(max(abs(v - 1) for q in m.ports.values() for v in q.out))
    w = 2 * H; tall = f', {n["rail-ramp"]} ramps, {len(m.supports)} supports' if n['rail-ramp'] else ''
    text = f'{w} x {w} tiles, {len(set(Y.blocks(m.inner).values()))} blocks, {len(m.inner)} signals inside{tall}\n{len(Y.together(m.inner))} of {len(Y.pairs)} pairs of routes at once; the track allows {len(Y.most)}\n{RATE[nm]} trains a minute'
    return draw.panel(m, title, text, w + 6, s)
if __name__ == '__main__':
    draw.page([[pic('2xT 38 wide', 'Two tracks each way: T'), pic('2x38 wide', 'Two tracks each way: compact'), pic('2x42 wide', 'Two tracks each way: middle'), pic('2x62 wide', 'Two tracks each way: all pairs')],
               [pic('106 raised', 'Raised, no crossings: every way direct'), pic('90 raised', 'Raised, no crossings: smaller'), pic('54 wide', 'For comparison: 54 wide, flat')]], 'junctions2.html',
              'Bigger junctions: each colour is one block', '<br>dark edges: raised track; wedge: ramp, wide end up; grey square: support. Trains a minute: random routes, more trains than can go through')
