import sys
from book import *
def plan(p, rate, raw, show=True):
    c, how = costs(raw); D = demand([(p, rate)], raw, how); n = 0
    for q in sorted(D, key=lambda p: -c[p]):
        if q in raw: show and print(f'  raw {q}{"~" if q in FLUID else ""} {D[q]:.2f}/s'); continue
        r = BOOK[how[q]]; n += r.count(q, D[q]); show and print(f'  {q}{"~" if q in FLUID else ""} {D[q]:.3g}/s: {r.count(q, D[q])} x {r.machine} {r.w}x{r.h} [{r.name}] from {", ".join(f"{a:g} {x}" + ("~" if x in FLUID else "") for x, a in r.i.items())}; also {[x + ("~" if x in FLUID else "") for x in r.o if x != q]}; rivals {[x.name for x in rivals(q, c)][1:]}')
    print(p, len([q for q in D if q not in raw]), 'things,', n, 'machines'); return c, how, D
RAW = {f'angels-ore{i}' for i in range(1, 7)} | {'wood', 'coal', 'water', 'angels-gas-natural-1', 'angels-liquid-multi-phase-oil', 'angels-thermal-water'}
if __name__ == '__main__': plan(sys.argv[1], float(sys.argv[2]), RAW)
