"""Try plans for one block scene in the game: python3.12 pickb.py FILE n seed trains[,trains] trafficseeds  lines:tail:fat:w0,w1,w2,w3 ..."""
import sys, arms, blockplan as bp, blocks, autosignal
f, n, sd, tr, ts = sys.argv[1:6]; B = blocks.blocks(int(n), int(sd)); rows = []
for a in sys.argv[6:]:
    *q, w = a.split(':'); lines, tail, fat = map(int, q); w = tuple(map(float, w.split(',')))
    try: P, T, where = bp.build(B, lines, tail, w, bool(fat)); assert not autosignal.verify(T), autosignal.verify(T); ex = blocks.fits(B, where, T)
    except (ValueError, AssertionError) as e: print(a, 'no:', str(e)[:300], flush=True); continue
    ex['plan'] = a; rows += arms.grid(B.scene, {a: T}, tuple(map(int, tr.split(','))), tuple(map(int, ts.split(','))), {a: ex}); print(a, ex, round(P.load()[1]), round(P.best, 3), flush=True)
arms.go(f, rows, batch=16 if int(n) < 40 else 8)
