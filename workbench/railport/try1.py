import os, sys, subprocess
from kit import *; from junctions import *; import export
def cells(lines):
    xs, ys = [], []
    for l in lines:
        n, p, *r = l.split(); x, y = map(int, p.split(',')); d = export.D16.index(r[0]) if r and r[0] in export.D16 else 0
        for a, b in export.CAT.cells(n, (x, y), d): xs.append(a); ys.append(b)
    return min(xs), min(ys), max(xs), max(ys)
def write(name, lines, more=''):
    b = cells(lines); open(name + '.ent', 'w').write('\n'.join(lines) + '\n')
    open(name + '.fk', 'w').write(f'module Whole box ({b[0]}, {b[1]}) ({b[2]}, {b[3]}) {{\n  l = Literal<file="{name}.ent"> @(0, 0)\n}}\nbox ({b[0]-6}, {b[1]-6}) ({b[2]+6}, {b[3]+6})\nw = Whole @(0, 0)\n{more}')
if __name__ == '__main__':
    T = signalled(cross2('NES')); N = Net().add('c', T)
    for a in T.ports: N.mate(f'c.{a}', f'e{a}', road_end(a, 10), 'W')
    K = N.finish(); L = export.track(K); write('tee', L); print(len(L), 'entities', cells(L), 'inner', len(getattr(T, 'inner', {})))
