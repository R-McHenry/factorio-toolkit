from evens import *
D = {'e12a': (12, lambda S: twins(S, [42, 148, 250], [72, 148, 240, 316], last=[98, 290], turns=NO)),
     'e12b': (12, lambda S: twins(S, [42, 148, 250], [48, 148, 240, 340], last=[98, 290], turns=NO))}
def cols(n, off, squeeze=0): return [96 * k + 26 + off + round(squeeze * ((n - 1) / 2 - k) / ((n - 1) / 2) / 2) * 2 for k in range(n)]
H4, H6 = [42, 192, 340], [42, 192, 384, 532]
D |= {'e6': (6, lambda S: twins(S, [42, 148], [90, 148, 206], turns=NO)), 'e6w': (6, lambda S: twins(S, [42, 148], [72, 148, 224], turns=NO)),
  'e24cross': (24, lambda S: twins(S, H4, [cols(6, 20)] * 2, turns=NO)),
  'e24kiss': (24, lambda S: twins(S, H4, [cols(6, 6), cols(6, 32)], turns=NO)),
  'e24half': (24, lambda S: twins(S, H4, [cols(6, 0), cols(6, 50)], turns=NO))}
for q in (8, 12, 16, 24): D[f'e24cross.{q}'] = (24, lambda S, q=q: twins(S, H4, [cols(6, 20)] * 2, turns=NO, seg=q)); D[f'e24kiss.{q}'] = (24, lambda S, q=q: twins(S, H4, [cols(6, 6), cols(6, 32)], turns=NO, seg=q))
for d in (-8, -6, -4, 4, 6, 8, 16, 20): D[f'e24d{d}'] = (24, lambda S, d=d: twins(S, H4, [cols(6, 20 - d // 4 * 2), cols(6, 20 - d // 4 * 2 + d)], turns=NO))
D |= {'e6g': (6, lambda S: diag(S, [36, 154], turns=NO)), 'e24g': (24, lambda S: diag(S, [36, 192, 348], turns=NO)), 'e24g4': (24, lambda S: diag(S, [36, 192, 348], jog=4, turns=NO)),
  'e24gn4': (24, lambda S: diag(S, [36, 192, 348], jog=-4, turns=NO))}
H24 = [36, 192, 348]; NAO = NEAR + ALONG + OVER; mid = [(146, 0, 2, NAO), (338, 0, 2, NAO), (434, 0, 2, NAO)]
D |= {'e24 near+over': (24, lambda S: diag(S, H24, turns=NAO)), 'e24 near+over, 3 passing': (24, lambda S: diag(S, H24, turns=NEAR + ALONG, passing=mid)),
  'e24 all, 3 passing': (24, lambda S: diag(S, H24, turns=NO, passing=mid)), 'e24 all+over': (24, lambda S: diag(S, H24, turns=ALL)), 'e24 jog, 1 passing': (24, lambda S: diag(S, H24, jog=4, turns=NO, passing=[(242, 0, 2, NO + OVER)]))}
T0 = {6: [3, 4, 5], 12: [6, 8, 9], 24: [12, 16, 18], 48: [24, 30, 36]}
if __name__ == '__main__':
    for n in sys.argv[1:]:
        k, f = D[n]; S = bench.scene(k); T = f(S).finish(); show(T, n); print(n, T.net.open, ways(S, T), flush=True); bench.check(S, T); bench.best(f, S, T0[k], seeds=(1, 2)); print(bench.holds(T, f'{S.name}-{T0[k][1]}', 14))
