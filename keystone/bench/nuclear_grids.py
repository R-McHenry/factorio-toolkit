"""The copper grids of a layout: python3.12 keystone/bench/nuclear_grids.py FILE.fkp"""
import sys
pole, par = {}, {}
def f(a):
    while par[a] != a: a = par[a]
    return a
for l in open(sys.argv[1]):
    t = l.split()
    if t and t[0] == "e" and "electric-pole" in t[2]: pole[t[1]] = t[3]; par.setdefault(t[1], t[1])
    if t and t[0] == "w" and t[2] == "copper": par.setdefault(t[3], t[3]); par.setdefault(t[4], t[4]); par[f(t[3])] = f(t[4])
g = {}
for k in pole: g.setdefault(f(k), []).append(pole[k])
print(len(g), "grids:", [(len(v), sorted(v)[:8]) for v in g.values()])
