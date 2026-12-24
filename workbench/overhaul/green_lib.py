import sys
from plan import *; from author import library
c, how, D = plan('logistic-science-pack', 0.2, RAW, False); want = [(how[p], BOOK[how[p]].count(p, D[p])) for p in sorted(D, key=lambda p: -c[p]) if p not in RAW]
part = int(sys.argv[1]) if len(sys.argv) > 1 else None
if __name__ == '__main__': library(want, 'green.json', show='-v' in sys.argv)
