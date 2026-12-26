"""NOT IN THE PLAN (tried from hour 78 on in both plays): the straight flight from home crosses three groups of nests, the builders went from three hundred to eighteen, and the eight drills stood for two hours. The north's ore, let into the structures' melters (make_northcopper.py, MELT), gave more.
The last copper. The far field (521,-164) and the north's hold a million and a third at hour 78 of the play from the kit, and a launch eats three thousand: the replay's home ran at a third from hour 95 on, its ship hung over Nauvis for structures while Ram loaded. The next field east, 922,-247..968,-202, holds 7.6 million: six of Vulcanus's drills on its middle, one belt four hundred cells west into the head of the far mine's own two lines, and nothing downstream changes.
Seven ports lead there from out_f (make_mines.py), each fifty from the last, and round each what nests in its reach is taken with mines before the next goes up; the look every quarter of an hour (lua/mineround.lua) then holds the ground. The ground is bare: one line of cliffs (ents/eastcopper_ground.txt, from a survey copy); ents/eastcopper_occ.txt is what stood at hour 78.
Writes out/ec_p0..6.fkp (port and its poles), ec_w0..6.fkp (the belt's stretch within that port's reach), ec_mine.fkp, ec_mine2.fkp, ec_guns0..1.fkp."""
from base import *
sys.path.insert(0, os.path.join(HERE, "lab"))
from way import search, pieces, took
PORTS = [(656, -136), (704, -138), (752, -138), (800, -138), (848, -142), (886, -172), (926, -206)]
FROM, X, Y = (609, -114), 945, [-239, -233, -227, -221]      # out_f's pole; the mine's belt; its drills' rows, two and two
def write(n, E, W=()): open(os.path.join(OUT, n + ".fkp"), "w").write(f"fkp 3 {n}\n" + "".join(f"e {l}\n" for l in E) + "".join(f"w 0 copper {w}\n" for w in W)); return len(E)
def ground():
    occ = {(int(a), int(b)): c for a, b, c in (l.strip().split(",") for l in open(os.path.join(HERE, "ents", "eastcopper_occ.txt"))) if int(a) < 625}
    return occ, {(int(a), int(b)) for a, b, _ in (l.split(",") for l in open(os.path.join(HERE, "ents", "eastcopper_ground.txt")))}
def line(p, q, full):
    """Big poles from P to Q, none over 28 cells on, on free ground (2 by 2)."""
    out, at = [], p; free = lambda x, y: not rect(x - 2, y - 2, x + 1, y + 1) & full
    while ((q[0] - at[0]) ** 2 + (q[1] - at[1]) ** 2) ** .5 > 28:
        near = [(a, b) for a in range(at[0] - 28, at[0] + 29) for b in range(at[1] - 28, at[1] + 29) if (a - at[0]) ** 2 + (b - at[1]) ** 2 <= 784 and free(a, b)]
        at = min(near, key=lambda c: (c[0] - q[0]) ** 2 + (c[1] - q[1]) ** 2); out.append(at)
    return out
def draw():
    occ, bad = ground(); full = set(occ) | bad; P = []; at = FROM; n = {}
    for k, (x, y) in enumerate(PORTS):
        x, y = next((x + a, y + b) for d in range(12) for a in range(-d, d + 1) for b in range(-d, d + 1) if not rect(x + a - 6, y + b - 3, x + a + 3, y + b + 3) & full); end = (x - 3, y); mid = line(at, end, full)
        ids = ["o"] + [f"m{i}" for i in range(len(mid))] + ["e"]
        n[f"ec_p{k}"] = write(f"ec_p{k}", [f"o big-electric-pole {at[0]},{at[1]}"] + [f"m{i} big-electric-pole {a},{b}" for i, (a, b) in enumerate(mid)] + [f"e big-electric-pole {end[0]},{end[1]}", f"p roboport {x},{y}"], [f"{a} {b}" for a, b in zip(ids, ids[1:])])
        for a, b in mid + [end]: full |= rect(a - 1, b - 1, a, b)
        full |= rect(x - 2, y - 2, x + 1, y + 1) | rect(x + 3, y - 3, x + 12, y + 5); P.append((x, y)); at = end
    for q in P: assert max(abs(q[0] - r[0]) for r in P[:1]) >= 0
    for a, b in zip([(612, -114)] + P, P): assert max(abs(a[0] - b[0]), abs(a[1] - b[1])) <= 50, (a, b)
    # the mine: two rows, then two more
    for t, rows in (("ec_mine", Y[2:]), ("ec_mine2", Y[:2])):
        E = [q for y in rows for q in (f"w{y} big-mining-drill {X - 3},{y} E", f"e{y} big-mining-drill {X + 3},{y} W", f"p{y} medium-electric-pole {X - 1},{y + 3}")] + [f"b{y} transport-belt {X},{y} S" for y in range(rows[0] - 2, rows[-1] + 4)]
        W = [f"p{a} p{b}" for a, b in zip(rows, rows[1:])]
        if t == "ec_mine2": E.append(f"p{Y[2]} medium-electric-pole {X - 1},{Y[2] + 3}"); W.append(f"p{Y[1]} p{Y[2]}")
        else:
            c, q = (X - 1, Y[3] + 3), at; m = []      # from its last pole to the last port's
            while (c[0] - q[0]) ** 2 + (c[1] - q[1]) ** 2 > 64: c = min(((a, b) for a in range(c[0] - 8, c[0] + 9) for b in range(c[1] - 8, c[1] + 9) if (a - c[0]) ** 2 + (b - c[1]) ** 2 <= 64 and (a, b) not in full and a != X), key=lambda v: (v[0] - q[0]) ** 2 + (v[1] - q[1]) ** 2); m.append(c)
            E += [f"m{i} medium-electric-pole {a},{b}" for i, (a, b) in enumerate(m)] + [f"far big-electric-pole {q[0]},{q[1]}"]; ids = [f"p{Y[3]}"] + [f"m{i}" for i in range(len(m))] + ["far"]; W += [f"{a} {b}" for a, b in zip(ids, ids[1:])]; full |= set(m)
        n[t] = write(t, E, W)
    full |= rect(X - 6, Y[0] - 3, X + 6, Y[-1] + 3)
    down = [((X, y), "S", "b") for y in range(Y[-1] + 4, -153)]; assert not {c for c, _, _ in down} & full, {c for c, _, _ in down} & full      # straight down, then straight west
    way = search((X, -153), "W", ((555, -149), "W"), full - {(555, -149)}, occ, box=(545, -156, 946, -145)); assert way, "no way"; way = down + way
    print(len(way), "steps", sum(h != "b" for _, _, h in way), "undergrounds")
    G = [[] for _ in P]
    for i, ((x, y), d, how) in enumerate(way):
        ks = [k for k, (a, b) in enumerate([(572, -112)] + P) if abs(a - x) <= 53 and abs(b - y) <= 53]; assert ks, (x, y); G[max(min(ks) - 1, 0)].append(i)
    for k, idx in enumerate(G):
        E = [l for i in idx for l in pieces(f"b{i}_", [way[i]])]; n[f"ec_w{k}"] = write(f"ec_w{k}", E) if E else 0
    # and half of it to the second line: the first one's smelters stood full while the structures' foundries, on the other, had none
    write("ec_split", ["y splitter 560,-153 W"] + [f"s{y} transport-belt 559,{y} S" for y in range(-152, -142)] + [f"t{x} transport-belt {x},-142 W" for x in (559, 558, 557)])
    RT = [(929, -244), (929, -234), (929, -224), (961, -244), (961, -234), (961, -224), (938, -249), (945, -251), (952, -249), (934, -214), (964, -206), (920, -212)]
    write("ec_guard", [f"t{k} rocket-turret {x},{y}" for k, (x, y) in enumerate(RT)])
    print(n, P); return P, n
def plan():
    """Each port gets twelve guns before a mine is laid: without them it was gone in the second minute, for fourteen nests sat round 740,-150, and the belts' ghosts drew 650 builders an hour into their fire. Then four rounds of the held ground's own strike (lua/mineround.lua: the nearest first, each with the mines it takes, or none), and only then the next."""
    L = ["[ # the last copper (make_eastcopper.py)", "  when built b and have land-mine >= 400"]
    gun = lambda x, y: ["  when have gun-turret >= 12", f"  paste out/guns12.fkp @{x},{y} ghosts force", "  at +2m", f"  game --file lua/arm.lua {x - 1},{y - 1},{x + 7},{y + 5} firearm-magazine=15 better=piercing-rounds-magazine", "  at +1m"]
    for k, q in enumerate(PORTS):
        L += ["  when have roboport >= 1 and have big-electric-pole >= 3", f"  ecp{k}: paste out/ec_p{k}.fkp @0,0 ghosts force", f"  when built ecp{k}"] + gun(q[0] + 4, q[1] - 2) + ["  when have land-mine >= 300"]
        ahead = " ahead=%d,%d" % PORTS[k + 1] if k + 1 < len(PORTS) else ""
        L += [l for i in range(5) for l in ("  game --file lua/mineround2.lua most=400" + ahead, "  at +4m")][:-1]
        L += ["  when have transport-belt >= 100", f"  ecw{k}: paste out/ec_w{k}.fkp @0,0 ghosts force"]
    return L + ["  when have big-mining-drill >= 4 and have transport-belt >= 20", "  ecm: paste out/ec_mine.fkp @0,0 ghosts force"] + gun(953, -214) + gun(912, -222) + [
        "  when built ecm and have big-mining-drill >= 4", "  ecn: paste out/ec_mine2.fkp @0,0 ghosts force", "  when built ecn", "  at +10m", "  when have land-mine >= 400", "  game --file lua/sow.lua field 905,-265,985,-190 step=6", "]"]
SPLIT = ["[ when built ecm and have splitter >= 1      # (make_eastcopper.py)", "  paste out/ec_split.fkp @0,0 ghosts force", "]",
         "[ when built ecn      # and all of the way once more: a piece laid on a nest is refused and leaves no ghost; in the replay one belt at 752 was missing"] + [l for i in range(2) for l in ("  at +20m", *(f"  paste out/ec_w{k}.fkp @0,0 ghosts" for k in range(7)))] + ["]"]
# All eight drills were gone within two hours, in both plays: the round that refills home's guns ends at x 620, and what stood here shot its first fifteen magazines and nothing more. Rocket turrets round the mine, three stands more, and rounds and rockets every quarter of an hour
ARM = ["  game --file lua/arm.lua 620,-300,1010,-60 firearm-magazine=15 below=6 better=piercing-rounds-magazine", "  game --file lua/rocketarm.lua surface=nauvis rocket=20 below=12"]
GUARD = ["[ when built ecn and have rocket-turret >= 12      # (make_eastcopper.py)", "  paste out/ec_guard.fkp @0,0 ghosts force"] + [l for x, y in ((966, -238), (916, -240), (941, -262)) for l in ("  when have gun-turret >= 12", f"  paste out/guns12.fkp @{x},{y} ghosts force")] + ["  at +3m"] + ARM + [l for _ in range(200) for l in ("  at +15m", *ARM)] + ["]"]
if __name__ == "__main__": draw()
