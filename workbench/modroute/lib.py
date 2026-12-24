import json, os, sys, time
from author import *
RAW = ('iron-plate', 'copper-plate')
def needs(p, rate, out=None):
    """What a target takes, all the way down: {product: the machine counts asked}"""
    out = {} if out is None else out
    if p in RAW: return out
    out.setdefault(p, set()).add(count(p, rate))
    for q, r in inputs(p, rate).items(): needs(q, r, out)
    return out
def library(targets, path='lib.json', tries=40, show=True):
    L = json.load(open(path)) if os.path.exists(path) else {}
    want = {}
    for p, r in targets: needs(p, r, want)
    for p, ns in want.items():
        for n in ns:
            if name(p, n) in L: continue
            t = time.time(); r = author(p, n, tries)
            if show: print(f'{name(p, n)}: ' + (f'{r[1][0]}x{r[1][1]} after {r[2]} shapes' if r else 'none works') + f', {time.time() - t:.1f} s', flush=True)
            if r: L[name(p, n)] = dict(product=p, n=n, text=r[0], size=r[1], inputs=list(recipe(p)[0])); json.dump(L, open(path, 'w'), indent=1)
    return L
if __name__ == '__main__': library([('automation-science-pack', 0.2), ('logistic-science-pack', 0.25)])
