"""M3: the far copper and coal. The lines are drawn here (trail.py): two copper belts, each two Mines merged, and one of coal, west past the north of M1's mine and down to the furnaces.
Far coal also feeds M1's furnaces, from the north end of their coal line, which leaves the near coal to M4."""
from base import *
from trail import trail, belts, poles
Y = (-13, -4, 5, 14)
L, P = [], lambda s: L.extend(s)
U = lambda x0, y0, x1, y1, d: [f"underground-belt {x0},{y0} {d} ug=in", f"underground-belt {x1},{y1} {d} ug=out"]
# two rows of drills on one belt
P(line((525, -135), (518, -135), (518, -141), (517, -141))); P(line((521, -142), (517, -142))); P(["splitter 516,-142 W"])
P(line((530, -156), (518, -156), (518, -150), (517, -150))); P(line((526, -149), (517, -149))); P(["splitter 516,-150 W"])
# ore into the furnaces: a splitter for each trunk
P(["splitter 198,-14 S"]); P(line((198, -13), (198, -12), (190, -12), (190, -13))[:-1]); P(line((199, -13), (199, -3), (190, -3), (190, -4))[:-1])
P(["splitter 202,4 S"]); P(line((202, 5), (202, 6), (190, 6), (190, 5))[:-1]); P(line((203, 5), (203, 15), (190, 15), (190, 14))[:-1])
for y in Y: P([f"transport-belt 190,{y} W", f"transport-belt 189,{y} W"])
# coal down past each input, and on into M1's line, whose first cells (191,16 and 191,17) come out
for i, y in enumerate(Y):
    P([f"splitter 190,{y - 2} S", f"transport-belt 190,{y - 1} S"]); P(U(191, y - 1, 191, y + 3, "S"))
    if i < 3: P(line((191, y + 4), (191, Y[i + 1] - 3)))
# plates: west out of each, then south beside M1's (x 156..159)
for x, y in zip((153, 154, 155), Y): P(line((164, y - 5), (x, y - 5), (x, 52)) + (U(x, 53, x, 55, "S") if x == 153 else line((x, 53), (x, 55))) + U(x, 56, x, 59, "S") + line((x, 60), (x, 92)))      # a pole stands on 153,54
P(line((164, 9), (160, 9), (160, 16)))                                       # the fourth on x 160 (x 152 is blue science's), under M1's four plate rows and its coal
for a, b in ((17, 19), (26, 28), (35, 37), (44, 46), (56, 58)): P(U(160, a, 160, b, "S"))
for a, b in ((20, 25), (29, 34), (38, 43), (47, 55), (59, 92)): P(line((160, a), (160, b)))
own = {}
def note(lines):
    for l in lines:
        w = l.split(); x, y = map(int, w[1].split(","))
        for q in [(x, y)] + ([(x + 1, y)] if w[0] == "splitter" and w[2] == "S" else [(x, y + 1)] if w[0] == "splitter" else []):
            if q in own: print("OVERLAP in the lines", own[q], "|", l)
            own[q] = l
note(L)
stands = Stands("m1.json"); m1 = set()
ORE = rect(518, -168, 562, -120) | rect(378, -168, 412, -129)
smelt = rect(160, -20, 191, 60)
bad = HARD | stands.cells | m1 | set(own) | ORE | smelt
ways = {}
for name, a, b, start in (("b", (515, -142), (202, 3), "W"), ("a", (515, -149), (198, -15), "W"), ("coal", (377, -148), (374, -84), "W"), ("coal2", (374, -83), (191, -16), "S")):      # the coal by way of 374,-84: within the ports' reach
    w = trail(a, b, bad - {a, b}, start, "S"); ways[name] = w; P(belts(w)); note(belts(w)); bad = bad | {c for c, _, _ in w}
    print(name, len(w), "cells, corners", [w[i][0] for i in range(1, len(w)) if w[i][1] != w[i - 1][1]][:24])
if __name__ == "__main__":
    PORTS = [(195, -28), (302, -70), (348, -70), (394, -70), (401, -117), (448, -132), (494, -128), (538, -116)]
    stop = []
    for p in PORTS:
        q = next((x, y) for r in range(0, 20) for x, y in sorted(rect(p[0] - r, p[1] - r, p[0] + r, p[1] + r), key=lambda c: abs(c[0] - p[0]) + abs(c[1] - p[1])) if not rect(x - 3, y - 3, x + 2, y + 2) & bad)
        stop.append(q); bad = bad | rect(q[0] - 2, q[1] - 2, q[0] + 1, q[1] + 1)
    print("ports", stop, "steps", [max(abs(a[0] - b[0]), abs(a[1] - b[1])) for a, b in zip([(232, 18), (278, -24)] + stop[1:], stop)])
    far = [(a, b) for a, b in zip([(278, -24)] + stop[1:], stop[1:]) if max(abs(a[0] - b[0]), abs(a[1] - b[1])) > 50]
    if far: sys.exit(f"roboports more than 50 apart make two networks: {far}")
    way = ways["b"][::-1]; big = poles(way, bad, ports=[p for p in stop[1:]])
    big = [p for i, p in enumerate(big) if not any(max(abs(p[0] - q[0]), abs(p[1] - q[1])) < 2 for q in big[:i])]
    ent("m3_ports", [f"p{i}: roboport {x},{y}" for i, (x, y) in enumerate(stop)] + [f"q{i}: big-electric-pole {x},{y}" for i, (x, y) in enumerate(big)])
    ent("m3_trunks", L)
    print("belts", len([l for l in L if "belt" in l]))
    K = ["logistics", "advanced-material-processing", "electric-energy-distribution-1"]
    keep = set(own)
    keep |= reserved("m4", "m4_wells", "m4_ports", "m4_frame")
    district("m3", box=(140, -190, 600, 96), stands=stands, research=K, keep=keep | {c for x, y in stop for c in rect(x - 2, y - 2, x + 1, y + 1)} - {c for x, y in stop for c in rect(x - 2, y - 2, x + 1, y + 1)}, parts={"m3_mine": ["m1", "m2", "m3", "m4", "k"], "m3_ports": ["ports"], "m3_smelt": []})
    district("m3_trunks", box=(140, -190, 600, 96), stands=stands, research=K, parts={"m3_long": []})
    print("belts end at", belt_ends("m3_mine", "m3_smelt", "m3_long"))
    # the last belt of the far coal's line stands where M1's near coal still comes down: a piece of its own, swapped in once the rest of the line stands (12 furnaces of M1 stood cold for half an hour before)
    p = os.path.join(OUT, "m3_long.fkp"); L = open(p).read().split("\n"); hop = [l for l in L if " underground-belt 191,17 S ug=out" in l]; assert len(hop) == 1, hop
    open(p, "w").write("\n".join(l for l in L if l not in hop)); open(os.path.join(OUT, "m3_hop.fkp"), "w").write("fkp 3 m3_hop\ne hop underground-belt 191,17 S ug=out\n")
