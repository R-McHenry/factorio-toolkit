"""Two pieces of single track that meet at each of the four angles (0, 22.5, 45, 67.5 degrees). Do their boxes overlap,
and what does the toolkit say?"""
from try2 import *
def oneway(steps, start=(0, 1, 4)):
    m = Module('t', False); x, y, h = m.run(start, steps); m.single('A', start[0], start[1], (start[2] + 8) % 16); m.single('B', x, y, h); return m
if __name__ == '__main__':
    for n, turnby in ((0, ''), (1, 'L'), (2, 'LL'), (3, 'LLL')):
        a = oneway('SS' + turnby); b = oneway('SSS', (*a.ports['B'].out, a.ports['B'].h))
        ca, cb = set(), set()
        for m, c in ((a, ca), (b, cb)):
            for p in m.pieces.values(): c |= export.CAT.cells(p.name, export.CAT.origin_of(p.name, p.x, p.y, p.d), p.d)
        t1, b1 = mod(f'one{n}', a); t2, b2 = mod(f'two{n}', b)
        ix = max(0, min(b1[2], b2[2]) - max(b1[0], b2[0]) + 1) * max(0, min(b1[3], b2[3]) - max(b1[1], b2[1]) + 1)
        open(f'ang{n}.fk', 'w').write(t1 + t2 + f'box (-30, -40) (40, 30)\na = One{n} @(0, 0)\nb = Two{n} @(0, 0)\n')
        print(f'{n * 22.5:5} degrees: cells both use {len(ca & cb)}, boxes overlap by {ix} cells, joint at {a.ports["B"].out}, on the edge of its box: {a.ports["B"].out[0] in (b1[0], b1[2] + 1) or a.ports["B"].out[1] in (b1[1], b1[3] + 1)}')
