"""junctions.html (and junctions.png by shot.js): the junctions before and after, each block in its own colour."""
import draw
from junctions import *
def pic(nm, m, extra=''):
    Y = yard(m); n = len(Y.pairs); w = 2 * round(max(abs(q.out[0] - 1) for q in m.ports.values()))
    text = f'{w} x {w} tiles, {len(set(Y.blocks(m.inner).values()))} block{"s" if m.inner else ""}, {len(m.inner)} signals inside\n{len(Y.together(m.inner))} of {n} pairs of routes can run at once; the track allows {len(Y.most)}{extra}'
    return draw.panel(m, nm, text, w + 4)
if __name__ == '__main__':
    L = layouts()
    draw.page([[pic('4-way as it was', L['4-way one block']()), pic('4-way, every signal that fits', L['4-way all that fit']()), pic('4-way, longer legs', L['38 wide signalled']())],
               [pic('T as it was', L['T one block']()), pic('T, fewest signals', L['T signalled']()), pic('4-way, lanes spread in the middle', L['54 wide signalled']())]], 'junctions.html')
