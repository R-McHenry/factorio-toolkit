"""Block plans ahead of the game: python3.12 makeplans.py scene:lines[f]:w0,w1,w2,w3 ..."""
import sys, time, blocks, blockplan as bp
for a in sys.argv[1:]:
    sc, l, w = a.split(':'); n, sd = map(int, sc[6:].split('s')); t = time.time(); B = blocks.blocks(n, sd); P = bp.search(B, int(l.rstrip('f')), tuple(map(float, w.split(','))), l.endswith('f')); print(a, round(P.best, 3), 'spare', round(P.area / sum(b.w * b.h for b in B.blocks), 2), 'way', round(P.load()[1]), f'{time.time() - t:.0f} s', flush=True)
