"""M4's water: a pump on the east lake and a line of pipes to the refineries, two roboports and big poles along it. The uranium and the reactors come by the same way."""
from base import *
from trail import poles
def pipe_run(*pts, reach=10):
    """Pipes through the corners `pts`: a pipe at each corner, pairs of pipe-to-ground between."""
    out = []
    OPP = {"E": "W", "W": "E", "N": "S", "S": "N"}
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        s = ((x1 > x0) - (x1 < x0), (y1 > y0) - (y1 < y0)); n = abs(x1 - x0) + abs(y1 - y0); d = SIDE[s]; i = 1
        out.append(f"pipe {x0},{y0}")
        while i < n:
            k = min(reach, n - 1 - i)
            if k < 2: out += [f"pipe {x0 + s[0] * j},{y0 + s[1] * j}" for j in range(i, n)]; break
            out += [f"pipe-to-ground {x0 + s[0] * i},{y0 + s[1] * i} {OPP[d]}", f"pipe-to-ground {x0 + s[0] * (i + k)},{y0 + s[1] * (i + k)} {d}"]; i += k + 1
    return out + [f"pipe {pts[-1][0]},{pts[-1][1]}"]
WAY = [(435, 163), (340, 163), (340, 91), (260, 91), (260, 92)]
if __name__ == "__main__":
    stands = Stands("m1.json"); stops = [(350, 168), (396, 168)]
    way = [((x, 163), "W", "belt") for x in range(430, 303, -1)]
    bad = HARD | stands.cells | reserved("m4") | {c for x, y in stops for c in rect(x - 2, y - 2, x + 1, y + 1)}
    big = poles(way[::-1], bad, ports=stops)
    big = [p for i, p in enumerate(big) if not any(max(abs(p[0] - q[0]), abs(p[1] - q[1])) < 2 for q in big[:i])]
    ent("m4w", ["q9: big-electric-pole 326,167", f"pump: offshore-pump 436,163 E"] + pipe_run(*WAY) + [f"p{i}: roboport {x},{y}" for i, (x, y) in enumerate(stops)] + [f"q{i}: big-electric-pole {x},{y}" for i, (x, y) in enumerate(big)])
    print("poles", big); hit = HARD & {tuple(map(int, l.split()[-2 if l.split()[-1] in "NESW" else -1].split(","))) for l in open(os.path.join(HERE, "ents", "m4w.ent")) if l[0] != "#"}; print("on hard ground", hit)
