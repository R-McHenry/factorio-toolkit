"""The batches of chunks_bench.py: name -> (platforms, warm seconds, step seconds, steps)."""
def P(at, w, l, n=0, s=0, e=0, wc=0, **more):
    return dict(at=at, w=w, l=l, n=n, s=s, e=e, wc=wc, **more)

B = {}
# parked over Nauvis: how the catch grows with the number of collectors and where they stand
B["nauvis_count"] = ([P("nauvis", 80, 30, n=k) for k in (1, 2, 4, 6, 8, 12, 17, 26)]
    + [P("nauvis", 200, 30, n=k) for k in (4, 8, 16, 33, 66)]
    + [P("nauvis", 30, 30, n=k) for k in (1, 2, 4, 10)], 360, 120, 30)
B["nauvis_side"] = ([
    P("nauvis", 80, 60, n=8), P("nauvis", 80, 60, s=8), P("nauvis", 80, 60, e=8), P("nauvis", 80, 60, wc=8),
    P("nauvis", 80, 30, n=8, s=8), P("nauvis", 80, 30, n=26, s=26, e=8, wc=8), P("nauvis", 80, 60, n=26, s=26, e=18, wc=18),
    P("nauvis", 30, 30, n=10, s=10, e=8, wc=8), P("nauvis", 200, 30, n=66, s=66, e=8, wc=8), P("nauvis", 30, 100, n=10, s=10, e=31, wc=31),
    P("nauvis", 30, 100, n=4, s=4, e=8, wc=8), P("nauvis", 80, 30, n=8, s=8, e=3, wc=3), P("nauvis", 200, 30, n=16, s=16, e=3, wc=3),
    P("nauvis", 400, 30, n=132), P("nauvis", 80, 30, n=8, q="legendary"), P("nauvis", 80, 30, n=26, q="legendary")], 360, 120, 30)

# parked over every place: the same hull swept of rocks (chunks as they spawn) and armed (with what shot rocks drop)
def _trio(at):
    return [P(at, 80, 60, n=8, s=8, e=5, wc=5, sweep=1), P(at, 80, 60, n=8, s=8, e=5, wc=5, guns=1), P(at, 200, 60, n=16, s=16, e=5, wc=5, guns=1)]
B["parked"] = (sum((_trio(a) for a in ("nauvis", "vulcanus", "gleba", "fulgora", "aquilo", "solar-system-edge")), []), 420, 30, 120)

# to find what speeds the thrusters give (width, thrusters, fuel percent)
B["speeds"] = ([P("nauvis-vulcanus", w, 30, n=4, d=0.3, hold=0.02, thrust=k, fuel=f)
    for w, k in ((30, 3), (80, 8), (200, 20)) for f in (10, 40, 100)], 60, 10, 6)

# flying, where only chunks spawn (Nauvis-Vulcanus just out of Nauvis, held at d 0.1): catch against speed, width, place
def _fly(w, f, **kv):
    return P("nauvis-vulcanus", w, 40, d=0.1, thrust={30: 3, 80: 8, 200: 20}[w], fuel=f, **kv)
B["fly_cal"] = ([_fly(w, f, n={30: 4, 80: 8, 200: 20}[w], e=4, wc=4) for w in (30, 80, 200) for f in (10, 20, 100)]
    + [_fly(80, f, n=k) for f in (10, 100) for k in (2, 4, 8, 16, 26)]
    + [_fly(80, 100, e=6, wc=6), _fly(80, 100, s=8), _fly(200, 100, n=66), _fly(30, 100, n=10), _fly(80, 100, n=26, q="legendary")], 90, 5, 180)

# the same, clean: held short of where medium rocks begin (d 0.07 to 0.12); dense fronts give the flux, sparse ones the collector's own ceiling
def _f2(w, f, n, **kv):
    return P("nauvis-vulcanus", w, 40, n=n, d=0.07, thrust={30: 3, 80: 8, 200: 20, 400: 40}[w], fuel=f, **kv)
B["fly_cal2"] = ([_f2(w, f, k) for w, k in ((30, 9), (80, 25), (200, 64), (400, 128)) for f in (5, 10, 20, 100)]
    + [_f2(200, f, k) for k in (8, 16) for f in (5, 10, 20, 100)]
    + [_f2(200, f, 16, q="legendary") for f in (10, 100)], 60, 3, 240)
# parked over Nauvis: how the all-round catch grows with a large hull, and what a small one gets
def _ring(w, l, **kv):
    return P("nauvis", w, l, n=max(1, w // 10), s=max(1, w // 10), e=max(1, l // 10), wc=max(1, l // 10), **kv)
B["parked_big"] = ([_ring(16, 16), _ring(20, 30), _ring(30, 30), _ring(60, 60), _ring(120, 120), _ring(400, 60), _ring(200, 200),
    _ring(30, 400), _ring(300, 200), _ring(1000, 60)], 600, 60, 60)

# whole routes, there and back, armed with endless rounds: what a ship catches, rocks shot and all
def _route(at, w, f):
    return P(at, w, 60, n={30: 8, 80: 20, 200: 50}[w], e=3, wc=3, d=0.0, loop=1, guns=1, thrust={30: 3, 80: 8, 200: 20}[w], fuel=f)
for nm, routes in (("routes_a", ("nauvis-vulcanus", "nauvis-gleba", "nauvis-fulgora")), ("routes_b", ("gleba-aquilo", "fulgora-aquilo", "aquilo-solar-system-edge"))):
    B[nm] = ([_route(r, w, f) for r in routes for w in (30, 80, 200) for f in (10, 100)], 0, 5, 360)

# asked again: three small parked hulls alike, and the narrow shuttle to Vulcanus slow and fast
B["again"] = ([P("nauvis", 30, 30, n=3, s=3, e=3, wc=3) for _ in range(3)]
    + [_route("nauvis-vulcanus", 30, 10), _route("nauvis-vulcanus", 30, 100), _route("nauvis-vulcanus", 80, 10)], 120, 30, 60)
