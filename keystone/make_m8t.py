"""The floor's belt from the floor works to chests beside M4's silo, and the splitter into M3's copper ore. Writes out/m8_trunk.fkp, out/m8_tap.fkp."""
from base import *
from trail import trail, belts
names = ("m1", "m3_long", "m3_mine", "m3_frame", "m3_ports", "m3_smelt", "m4", "m4_water", "m4_frame", "m4_ports", "m4_silo", "m4_wells", "m5a_way", "m5a_frame", "m8", "m8_frame", "m8_ports", "m8_mine", "ring2_port", "carriers")
bad = HARD | set(Stands("m1.json").cells)
for n in names: bad |= cells(read_layout(os.path.join(OUT, n + ".fkp")))
bad |= cells(read_layout(os.path.join(ROOT, "spine", "out", "uranium.fkp"))) | cells(read_layout(os.path.join(ROOT, "spine", "out", "nuclear.fkp"))) | cells(read_layout(os.path.join(ROOT, "spine", "out", "nuclear_b.fkp")))
bad |= {(x + i, y + j) for f in ("ring.txt", "ring2.txt") for l in open(os.path.join(HERE, "ents", f)).read().split() for x, y in [map(int, l.split(","))] for i in range(4) for j in range(4)} | {(x + i, y + j) for x, y in [(292, 85), (316, 85), (336, 90), (337, 114)] for i in range(4) for j in range(4)}
PORTS = [(278, -24), (232, 18), (192, 66), (302, -71), (348, -70), (394, -70), (401, -117), (448, -132), (440, -60), (482, -54), (240, 115), (306, 133), (302, 172), (258, 176)]
def dark(c): return not any(max(abs(c[0] - a), abs(c[1] - b)) <= 53 for a, b in PORTS)
A, WAY, B = (434, -55), [((325, -30), "W"), ((284, 30), "S"), ((284, 80), "E"), ((323, 80), "S")], (298, 186)      # by way of ground the ports of M3, M1, the ring and M4 reach
w, a, d = [], A, "S"; walls = bad | {(x, y) for x in range(230, 450) for y in range(-140, 200) if dark((x, y))}
for b, e in WAY + [(B, "W")]:
    leg = trail(a, b, walls - {a}, d, e); w += leg if not w else leg[1:]; walls |= {c for c, _, _ in leg}; a, d = b, e
L = belts(w)
C = "connect_to_logistic_network=true logistic_condition='{\"comparator\":\"<\",\"constant\":1100,\"first_signal\":{\"name\":\"space-platform-foundation\",\"type\":\"item\"}}'"
END = [f"inserter {x},185 S {C}" for x in (303, 304)] + ["passive-provider-chest 303,184", "passive-provider-chest 304,184"]      # lit by the yard's poles (make_m6.py)
if __name__ == "__main__":
    print(len(w), "cells, corners", [w[i][0] for i in range(1, len(w)) if w[i][1] != w[i - 1][1]], "undergrounds", sum(k == "in" for _, _, k in w), "| out of reach", sum(dark(c) for c, _, _ in w))
    def write(n, lines): open(os.path.join(OUT, n + ".fkp"), "w").write(f"fkp 3 {n}\n" + "".join(f"e e{k} {l}\n" for k, l in enumerate(lines)))
    write("m8_trunk", L + END); write("m8_tap", ["splitter 506,-142 W"]); c = cells(read_layout(os.path.join(OUT, "m8_trunk.fkp"))); print("on others:", sorted(c & bad - {A})[:5])
