"""M8b, the floor works (m8.fk): compiled on M1's reading, kept off M3, its guard and everything south."""
import re
from base import *
M3 = ("m3_long", "m3_mine", "m3_frame", "m3_ports", "m3_hop", "m5a_way", "m5a_frame", "m4_water", "m4_ports")
GUARD = [(564, -158), (564, -140), (562, -122), (544, -108), (530, -172), (508, -160), (364, -155), (392, -170), (422, -150), (380, -128)]
CHAIN = [l for l in open(os.path.join(HERE, "ents", "m3_ports.ent")).read().split("\n") if "big-electric-pole" in l]      # M3's own poles, named again so that ours find them
PIECES = ["a: roboport 488,-100", "b: roboport 482,-54", "c: roboport 440,-60", "n1: big-electric-pole 484,-117", "n2: big-electric-pole 484,-107", "n3: big-electric-pole 516,-108", "n4: big-electric-pole 401,-133", "e1: medium-electric-pole 397,-141", "e2: medium-electric-pole 390,-141"] + [f"d{i}{k}: medium-electric-pole {527 + 7 * k},{y - 2}" for i, y in enumerate((-88, -81, -74, -67)) for k in range(5)] + CHAIN      # the drills' poles stand in the gap between two cells
PIECES = [p for p in PIECES if p.split(':')[0] not in os.environ.get('DROP', '').split(',') and not re.match(r'd\d\d', p.split(':')[0])]
TAG = os.environ.get('TAG', '')      # TAG=x: a trial, written beside the real one
ent("m8_ports" + TAG, PIECES)
if __name__ == "__main__":
    keep = set().union(*(cells(read_layout(os.path.join(OUT, n + ".fkp"))) for n in M3)) | {(x + i, y + j) for x, y in GUARD for i in range(-1, 9) for j in range(-1, 7)}
    if TAG: open(os.path.join(HERE, "m8" + TAG + ".fk"), "w").write(open(os.path.join(HERE, "m8.fk")).read().replace("ents/m8_ports.ent", f"ents/m8_ports{TAG}.ent"))
    d, lay = district("m8" + TAG, box=(385, -148, 570, -40), stands=Stands("m1.json"), keep=keep, others=[(read_layout(os.path.join(OUT, "m3_ports.fkp")), (0, 0))], research=["logistics", "advanced-material-processing", "electric-energy-distribution-1", "automation-2", "fast-inserter", "rocket-silo"], hands=("inserter", "long-handed-inserter", "fast-inserter"),
        parts={"m8_ports" + TAG: ["ports"], "m8_mine" + TAG: ["m1", "m2", "m3", "m4", "k"], "m8" + TAG: []})
    # the poles of the drills the compile leaves dark: in the gaps between the cells of each Mine, wired to those it placed
    base = read_layout(os.path.join(OUT, "m8_frame.fkp")); have = {tuple(base.xy(e)): e.name for e in base.entities.values() if is_pole(e)}
    new = {(x, y): "medium-electric-pole" for y in (-90, -83, -76, -69) for x in (534, 541, 548, 555)} | {(383, -141): "medium-electric-pole"}
    hit = {c for x, y in new for c in [(x, y)]} & cells(read_layout(os.path.join(OUT, "m8_mine.fkp"))); print("  drill poles on something:", sorted(hit))
    allp = {**{p: n for p, n in have.items() if any(max(abs(p[0] - x), abs(p[1] - y)) <= 9 for x, y in new)}, **{p: n for p, n in new.items() if p not in have}}
    key = {p: f"p{i}" for i, p in enumerate(sorted(allp))}; W = [(a, b) for a in new for b in allp if a != b and (b not in new or a < b) and ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** .5 <= 9]
    W += [((525, -75), (525, -69)), ((525, -86), (534, -86))]      # two of the compile's own that it left alone
    # each wire once, and no more of them than joins everything
    seen = {p: p for p in allp}
    def top(p):
        while seen[p] != p: p = seen[p]
        return p
    keep_ = []
    for a, b in sorted(W, key=lambda w: (w[0][0] - w[1][0]) ** 2 + (w[0][1] - w[1][1]) ** 2):
        if top(a) != top(b): seen[top(a)] = top(b); keep_.append((a, b))
    open(os.path.join(OUT, "m8_drillpoles.fkp"), "w").write("fkp 3 m8_drillpoles\n" + "".join(f"e {key[p]} {n} {p[0]},{p[1]}\n" for p, n in sorted(allp.items())) + "".join(f"w 0 copper {key[a]} {key[b]}\n" for a, b in keep_))
    print("  drill poles", len(new), "wires", len(keep_), "groups", len({top(p) for p in new}))
