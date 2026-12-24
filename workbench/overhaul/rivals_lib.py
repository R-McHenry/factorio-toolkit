import sys, json
from plan import *; import author
c, how, D = plan('logistic-science-pack', 0.2, RAW, False); base = {(how[p], BOOK[how[p]].count(p, D[p])) for p in D if p not in RAW}; E = dict(D); want = []; made = {p for p in D}
for p in list(D):
    if p in RAW: continue
    for r in rivals(p, c):
        k = r.name, r.count(p, D[p])
        if k in base or k in want: continue
        want.append(k)
        for q, a in r.i.items():                                                 # what a rival needs that nothing makes yet, down to raw
            for z, v in demand([(q, D[p] * a / r.o[p])], RAW, how).items():
                if z in RAW or z in made: continue
                made.add(z); w = how[z], BOOK[how[z]].count(z, v); w in want or want.append(w)
print(len(want), 'more modules:', *[f'{a} x{b}' for a, b in want], sep='\n  ')
if __name__ == '__main__' and '-go' in sys.argv:
    author.cf.ProcessPoolExecutor = (lambda f: lambda n: f(1))(author.cf.ProcessPoolExecutor); author.library(want, 'rivals.json')
