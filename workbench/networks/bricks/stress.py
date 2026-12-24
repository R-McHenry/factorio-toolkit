"""A long link and many stations: does the bench see a crowded trunk, and does it see a lock-up? (a check of the bench)"""
import bench, nets, kit
def named(T):
    for n, s in T.stops: s.name = n
    return T, bench.Scene('x', 0, 0, [bench.Site(n, n[0], *s.pos, 1) for n, s in T.stops], [])
T, S = named(nets.hybrid(6).finish()); S = S._replace(name='hybrid12'); bench.best(lambda _: T, S, [2, 4, 6, 8, 10], seeds=(1,), minutes=5)
