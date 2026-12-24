"""Every rail of a compiled layout, by its place in the game, against the kit's."""
import re, sys, export
from kit import SYMMETRIC
want = set(open('want.txt').read().split('\n')); got = set()
for l in open(sys.argv[1]):
    q = re.match(r'e \S+ (straight-rail|curved-rail-a|curved-rail-b|half-diagonal-rail) (-?\d+),(-?\d+)(?: ([NESW]+)\b)?', l)
    if q:
        d = export.D16.index(q[4] or 'N'); x, y = export.CAT.centre_of(q[1], (int(q[2]), int(q[3])), d); got.add(f'{q[1]} {int(x)},{int(y)} {d % 8 if q[1] in SYMMETRIC else d}')
print('rails wanted', len(want), 'got', len(got), 'the same', len(want & got)); print('missing', sorted(want - got)[:3], 'extra', sorted(got - want)[:3])
