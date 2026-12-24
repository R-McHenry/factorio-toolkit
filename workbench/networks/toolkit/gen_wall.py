"""A wall of bricks as toolkit source: gen_wall.py OUT COURSES COLUMNS PITCH OFFSET. Two bays on every side road, of one kind."""
import sys
out, C, K, P, off = sys.argv[1], *map(int, sys.argv[2:6]); kinds = sys.argv[6] if len(sys.argv) > 6 else 'check'
L = ['import Road, Line, Straight, Fork, Branch, Branches, Station from "rail.fk"', f'box (-120, -40) ({P*K+160}, {100*C+100})', '''
module CornerL box (0, -1) (15, 21) {
  plug e: Road @(15, 0, e)
  plug s: Line @(3, 21, s)
  track main: e, s
}
module CornerR box (0, -1) (15, 21) {
  plug w: Road @(0, 5, w)
  plug s: Line @(13, 21, s)
  track main: w, s
}
module EndL<n, s, len> box (0, -14) ($len - 1, 19) {
  plug e: Road @($len - 1, 0, e)
  plug n: Line @($n - 1, -14, n)
  plug s: Line @($s, 19, s)
  track main: e, n, s
}
module EndR<n, s, len> box (0, -14) ($len - 1, 19) {
  plug w: Road @(0, 5, w)
  plug n: Line @($n - 1, -14, n)
  plug s: Line @($s, 19, s)
  track main: w, n, s
}''']
n = 0
kind = lambda c, k: 'AB'[(c + k) % 2] if kinds == 'check' else 'AB'[k % 2]
for c in range(C + 1):
    # the joints of highway c hang from the side roads above it; the first highway is laid from its west end
    for k in range(K):
        w, e = k == 0, k == K - 1; at = f'@v{c-1}_{k}b.w by n' if c else ''
        if c == 0:
            if w: L.append('h0_0 = CornerL @(0, 0)')
            else: L.append((f'h0_{k} = CornerR' if e else f'h0_{k} = Branch<len=28, at=13>') + f' @r0_{k-1}.e by w')
        elif c == C:                                            # the last one: joints turned half round
            L.append(f'h{c}_{k} = ' + ('CornerR' if w else 'CornerL' if e else 'Branch<len=28, at=15>') + f' @v{c-1}_{k}b.w by s')
        else:
            s = off if c % 2 else -off                          # the side roads below stand `off` tiles over
            a, b = 13 + max(0, -s), 13 + max(0, s); ln = max(a, b) + 15
            L.append(f'h{c}_{k} = ' + (f'EndL<n={a}, s={b}, len={ln}>' if w else f'EndR<n={a}, s={b}, len={max(a, b) + 3}>' if e else f'Branches<len={ln}, north={a}, south={b}>') + f' {at}')
    east, west = ('e', 'w')
    for k in range(K - 1):
        l = f'h{c}_{k}.' + ('w' if c == C else 'e'); r = f'h{c}_{k+1}.' + ('e' if c == C else 'w')
        if c == 0: L.append(f'r0_{k} = Straight<n={(P - (12 if k == 0 else 14) - 13) // 2}> @{l} by w')
        else: L.append(f'r{c}_{k} = Straight<n=fit> @{l} by w to {r} by e')
    if c < C:
        for k in range(K):
            q = kind(c, k); L += [f'v{c}_{k}a = Fork<len=26, at=13> @h{c}_{k}.s by w', f'v{c}_{k}b = Fork<len=26, at=13> @v{c}_{k}a.e by e',
                                  f's{c}_{k}a = Station<name="{q}"> @v{c}_{k}a.s', f's{c}_{k}b = Station<name="{q}"> @v{c}_{k}b.s']
open(out, 'w').write('\n'.join(L) + '\n')
