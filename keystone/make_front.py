"""Front depots: buffer chests with turrets, piercing rounds and repair packs beside the far ports, and a hand that tops up the robots. The bench of hour 20 (evolution .59): blocks brought from home's store, 400 cells off, were shot as they came (130 turrets, stock to nothing); out of buffer chests thirty-six stand loaded in 45 seconds, and stepping up 40, 28, 18, 15 cells the whole cluster fell for about twenty. The robots had gone from 477 at hour 14 to 88, not one free.
Writes out/front.fkp and gives the plan FRONT (depots, then the strikes north-east and south-west) and strike() to the later stages."""
from make_m7 import *
from make_creep import STANDS
from make_m10 import GUARD
def buffer(goods): return "request_filters='{\"sections\":[{\"filters\":[" + ",".join('{"comparator":"=","count":%d,"index":%d,"name":"%s","quality":"normal"}' % (n, i + 1, g) for i, (g, n) in enumerate(goods)) + "],\"index\":1}]}'"
FULL = 300      # construction robots the whole net is to hold
FEED = "circuit_enabled=true circuit_condition='{\"comparator\":\"<\",\"constant\":%d,\"first_signal\":{\"name\":\"signal-T\",\"type\":\"virtual\"}}'" % FULL
HOLD = [("gun-turret", 100), ("piercing-rounds-magazine", 800), ("repair-pack", 100)]
def depot(tag, port, d=1):
    """Beside a port (its south side, or north with d=-1): two buffer chests, and a hand from the first into the port. The hand takes only what a port holds: robots and repair packs."""
    x, y = port; a = y + 2 if d == 1 else y - 3; b = a + d; side = "S" if d == 1 else "N"
    return [f"{tag}i fast-inserter {x},{a} {side} {FEED}", f"{tag}b0 buffer-chest {x},{b} {buffer(HOLD + [('construction-robot', 20)])}", f"{tag}b1 buffer-chest {x + 1},{b} {buffer(HOLD)}", f"{tag}q medium-electric-pole {x - 1},{a}"]
NE1, NE2 = (493, -128), (538, -116)
def port(tag, at): return [f"{tag}port roboport {at[0]},{at[1]} read_robot_stats=true"], [f"red {tag}port {tag}i"]
def write(name, depots, poles):
    """DEPOTS: tag -> (port, side); POLES: standing pole and the new one it feeds."""
    E, W = [], []
    for t, (at, d) in depots.items(): e, w = port(t, at); E += e + depot(t, at, d); W += w
    for k, (x, y, kind, to) in enumerate(poles): E.append(f"s{k} {kind} {x},{y}"); W.append(f"copper s{k} {to}")
    open(os.path.join(OUT, name + ".fkp"), "w").write(f"fkp 3 {name}\n" + "".join(f"e {l}\n" for l in E) + "".join(f"w 0 {w}\n" for w in W)); print(name, len(E))
GAPS = (40, 28, 18, 15)
def strike(port, times=1, blocks=3, reach=55, gaps=GAPS, keep=None, back_reach=70):
    """Step by step up to the nests round a port, each step under the guns of the last; every order at its set time, and what stands there afterwards comes home but for the plan's own stands."""
    at = f"port={port[0]},{port[1]} reach={reach}"; out = []
    for t in range(times):
        out += [f"  when have gun-turret >= {32 * blocks} and have piercing-rounds-magazine >= {480 * blocks}"]
        for k, g in enumerate(gaps):
            if k >= 2: out += [f"  game --file lua/creep.lua back port={port[0]},{port[1]} reach={back_reach} far=32 keep=0,0,0,0      # the stands left behind are the next step's turrets", "  at +1m"]
            out += [f"  game --file lua/creep.lua go {at} blocks={blocks} gap={g} rounds=20 round=piercing-rounds-magazine", "  at +3m"]
        out += home(port, back_reach, keep) + ["  at +4m"]
    return out[:-1]
def home(port, reach, keep=None):
    keep = STANDS + (keep or []); near = [(x, y, w, h) for x, y, w, h in keep if abs(x - port[0]) < reach + 10 and abs(y - port[1]) < reach + 10]
    return [f"  game --file lua/creep.lua back port={port[0]},{port[1]} reach={reach} keep=" + (";".join("%d,%d,%d,%d" % (x - 1, y - 1, x + w, y + h) for x, y, w, h in near) or "0,0,0,0")]
SW = (88, 165)
OIL = (194, 224)      # home's wells: in one play five nests and seven worms settled thirty cells before their stands at hour 13, and ground down 270 turrets an hour, more than are made
NE3 = (572, -112)      # the cluster at 607..637,-150..-115 lies 70 from the far port: out of its robots' reach with fifteen cells between. Thirty-five further on a port sees all of it
MID = (528, -48)      # M8b's south
LAKE, NORTH, WEST = (296, -156), (344, -178), (204, -134)      # M10's ports: their depots are out/front_north.fkp
def rounds(*ports, **kw): return [l for k, p in enumerate(ports) for l in (["  at +4m"] if k else []) + strike(p, **kw)]
# The pocket between the far mines and the oil works: nobody's ports reach it, and what flies from the works to the mines goes straight over. At hour 12.0 it is empty, at 12.3 nine nests stood in it, and later they cost three hundred robots in half an hour, or a hundred and eighty turrets to take. So it is held from the start of M7 on, by three ports with twelve guns either side: nothing settles beside what stands.
P1, P2, P3 = (448, -28), (448, 22), (496, -5)
HELD = [(434, -30, 8, 6), (453, -30, 8, 6), (434, 20, 8, 6), (453, 20, 8, 6), (482, 4, 8, 6), (502, 4, 8, 6)]
gun = lambda k, at: [f"  {k}: paste out/guns12.fkp @{at[0]},{at[1]} ghosts force", f"  game --file lua/arm.lua {at[0] - 1},{at[1] - 1},{at[0] + 7},{at[1] + 5} firearm-magazine=12"]
HOLD_IT = ["[ when have roboport >= 3 and have gun-turret >= 60 and have big-electric-pole >= 6      # the pocket between the mines and the works, while it is empty (make_front.py)", "  pb: paste out/pocket_b.fkp @0,0 ghosts force"] + gun("ga", HELD[0]) + gun("gb", HELD[1]) + ["  when built pb and built ga and built gb", "  pd: paste out/pocket_d.fkp @0,0 ghosts force"] + gun("ge", HELD[4]) + gun("gf", HELD[5]) + ["  when built pd and built ge and built gf and have gun-turret >= 24", "  pc: paste out/pocket_c.fkp @0,0 ghosts force"] + gun("gc", HELD[2]) + gun("gd", HELD[3]) + ["]"]
# M10's and M11's stands in the north
MORE = [(316, -242), (262, -234), (206, -222), (174, -196), (414, -177), (148, -118), (100, -126), (60, -130), (22, -120), (22, -78)]
NORTHERN = [(x, y, 8, 6) for x, y in GUARD + MORE]
FW = (32, -103)      # M11's westernmost port
# The northern ground has a stage of its own, from hour 6.3 on (north.plan): then nothing lives there. By hour 7.7 six nests and five worms stand by the lake, by hour 10.9 as many in the west, at hour 14 seven more between them: and each cluster struck then had the next behind it, two hundred and forty turrets and as many builders an hour. First three ports and two stands on the lake's shore, before that cluster comes; then all of M10's ground and M11's, out of stores that lie full from hour 8 to 11
guards = lambda tag, L, least=40: [q for k, at in enumerate(L) for q in [f"  when have gun-turret >= {least}"] + gun(f"{tag}{k}", at) + ["  at +30s"]]
NORTH_PLAN = ["# The north, taken while it is empty (written by make_front.py)", "from m3b", "[ when made construction-robot >= 60 and have roboport >= 3", "  na: paste out/north_a.fkp @0,0 ghosts", "  when built na"] + guards("ga", [(262, -156), (300, -158)], 24) + ["  when have medium-electric-pole >= 60 and have roboport >= 2", "  n1: paste out/m10a_near.fkp @0,0 ghosts", "  when built n1"] + guards("gn", [q for q in GUARD if q not in ((262, -156), (300, -158))], 50) + ["  paste out/m10a_far.fkp @0,0 ghosts force", "  when have medium-electric-pole >= 60 and have roboport >= 3", "  n4: paste out/m11a_frame.fkp @0,0 ghosts", "  n5: paste out/m11a_ports.fkp @0,0 ghosts", "  when built n4 and built n5"] + guards("gm", MORE[:5], 50) + ["  when have medium-electric-pole >= 60 and have roboport >= 3", "  w1: paste out/m11b_near.fkp @0,0 ghosts", "  when built w1", "  paste out/m11b_far.fkp @0,0 ghosts force"] + guards("gl", MORE[5:], 50) + ["  save ground", "]",
         "on nortour repeat 10m when made construction-robot >= 60 do game --file lua/arm.lua -100,-300,620,-220 firearm-magazine=12 below=4 better=piercing-rounds-magazine", "end +300m", ""]
def shore():
    """M10a's ports 1, 2 and 6 and the shortest chain of its poles to them, from those that stand."""
    from collections import deque
    A = open(os.path.join(OUT, "m10a_frame.fkp")).read().split("\n"); P = {l.split()[1]: (l, tuple(map(int, l.split()[3].split(",")))) for l in A if l.startswith("e ")}; near = {}
    for l in A:
        if l.startswith("w 0 copper"): a, b = l.split()[3:5]; near.setdefault(a, []).append(b); near.setdefault(b, []).append(a)
    ports = [l for l in open(os.path.join(OUT, "m10a_ports.fkp")).read().split("\n") if l.startswith("e ") and l.split()[3] in ("254,-98", "250,-136", "296,-156")]
    par = {k: None for k in P if k.startswith("+stands")}; q = deque(par)
    while q:
        k = q.popleft()
        for m in near.get(k, []):
            if m not in par: par[m] = k; q.append(m)
    keep = set()
    for l in ports:
        x, y = map(int, l.split()[3].split(",")); ok = [k for k, (e, (a, b)) in P.items() if "medium" in e and k in par and abs(a + .5 - x) < 5.4 and abs(b + .5 - y) < 5.4]; assert ok, l
        def way(k):
            w = []
            while k: w.append(k); k = par[k]
            return w
        keep |= set(min((way(k) for k in ok), key=len))
    W = [f"w 0 copper {k} {par[k]}" for k in keep if par[k]]
    f, t = os.path.join(OUT, "north_a.fkp"), "fkp 3 north_a\n" + "\n".join([P[k][0] for k in sorted(keep)] + ports + W) + "\n"
    if not os.path.exists(f) or sorted(open(f).read().split("\n")) != sorted(t.split("\n")): open(f, "w").write(t)      # the wires come out of a set: the same ones in another order sent a play back to hour 6; print("north_a", len(keep), "poles")
def split(frame, ports, tag, far):
    """A stage's poles and ports in two parts, near and far, with the wires that belong to each."""
    A = open(os.path.join(OUT, frame + ".fkp")).read().split("\n") + [l for l in open(os.path.join(OUT, ports + ".fkp")).read().split("\n") if l.startswith("e ")]; at = {l.split()[1]: tuple(map(int, l.split()[3].split(","))) for l in A if l.startswith("e ")}
    W = [l for l in A if l.startswith("w ")]; F = {k for k, q in at.items() if far(*q)}; link = {q for l in W for q in l.split()[3:5] if set(l.split()[3:5]) & F} - F
    for name, keep in ((tag + "_near", set(at) - F), (tag + "_far", F | link)): open(os.path.join(OUT, name + ".fkp"), "w").write(f"fkp 3 {name}\n" + "".join(l + "\n" for l in A if l.startswith("e ") and l.split()[1] in keep) + "".join(l + "\n" for l in W if set(l.split()[3:5]) <= keep and (name.endswith("near") or set(l.split()[3:5]) & F))); print(name, len(keep))
PORTS = ((302, 172), (240, 115), (195, -28), (232, 18), (278, -24), (404, 124))
# Turrets and ports out of the robots' store: the mall's two benches gave two turrets a minute at hour 14, when the new ground wanted eighty-four, and one port in eight minutes
CELLS = [("t0", 188, 166, 1, "gun-turret", "iron-gear-wheel=10 copper-plate=10 iron-plate=20", 3, 160), ("t1", 191, 173, -1, "gun-turret", "iron-gear-wheel=10 copper-plate=10 iron-plate=20", 3, 160), ("rp", 194, 173, -1, "roboport", "steel-plate=45 iron-gear-wheel=45 advanced-circuit=45", 1, 9)]
def arms_more():
    E = ["s0 medium-electric-pole 191,168", "s1 medium-electric-pole 194,168"]
    for t, x, y, d, item, goods, k, most in CELLS:
        a, c = y + 2 * d, y + 3 * d; near, far = ("S", "N") if d == 1 else ("N", "S")
        E += [f"{t}m assembling-machine-2 {x},{y} recipe={item}", f"{t}a fast-inserter {x - 1},{a} {near}", f"{t}o inserter {x + 1},{a} {far} {LIM(item, most)}", f"{t}r buffer-chest {x - 1},{c} {buffer([(g, int(n) * k) for g, n in (q.split('=') for q in goods.split())])}", f"{t}p passive-provider-chest {x + 1},{c}", f"{t}q medium-electric-pole {x},{a}"]
    # and iron for them: the robots' one tap gave sixty plates a minute, the benches eat four hundred, and the freighter's plates come out of the same store
    for k, (hx, hy, d, cy) in enumerate(((175, 154, "N", 155), (183, 152, "S", 151), (186, 152, "S", 151))): E += [f"fe{k} fast-inserter {hx},{hy} {d} {LIM('iron-plate', 3000)}", f"fc{k} passive-provider-chest {hx},{cy}"]
    fkp("arms_more", E, ["s0 t0q", "s0 t1q", "s1 rpq"])
FRONT = ["[ when research logistic-system and made buffer-chest >= 3", "  paste out/arms_more.fkp @0,0 ghosts      # turrets and ports by robot (make_front.py)", "]", "[ when research logistic-system and made buffer-chest >= 18      # the far ports hold turrets, rounds and robots of their own (make_front.py)", "  decon 217,185,217,185      # the carriers' works asks for its own red circuits from here on: hour 21 had ninety-seven carriers and not one free", "  at +1m", "  paste out/carriers_ask.fkp @0,0 ghosts force", "  game --file ../spine/lua/limit.lua 218,188 100", "  f: paste out/front.fkp @0,0 ghosts force", "  save front", "]",
         "[ when built f"] + [q for x, y in PORTS for q in ("  when have logistic-robot >= 50", f"  carry logistic-robot 50 in @{x},{y} --name roboport", "  at +2m")][:-1] + ["]",      # the stock must show what left it, or all six orders fall on the first fifty
        
         "[ when built f      # and the nests in reach of the stands are taken out, once, while the worms are weak: at evolution .66 the same strikes cost two hundred turrets an hour, where a home that left its neighbours alone at forty cells had lost none in nine"] + ["  e: paste out/front_east.fkp @0,0 ghosts force"] + rounds(NE1, OIL, MID) + ["  at +4m", "  when built e"] + rounds(NE3, SW) + ["  paste out/front_north.fkp @0,0 ghosts force", "  save struck", "]"]      # no strikes from the northern ports: nothing lives on their ground since the north was taken at hour 6, and the four rounds cost a hundred turrets and a hundred builders
HOME = (62, 165)      # the port at home's south, ninety builders in it: twelve nests settled at 0,205 an hour after the front's rounds, just out of the sight of 88,165, and three big worms of theirs took 270 turrets an hour out of the south line
# Home's south and the wells again: at once, and every four hours while the worms are weak. A round that finds nothing costs nothing. It waits for the front's save (run.plan's name for it), and stands last in the stage, so that plays under way go on
AGAIN = ["[ when built sv_struck      # home's south again and again (make_front.py)"] + "\n  at +4h\n".join(["\n".join(rounds(HOME, OIL))] * 6).split("\n") + ["]"]
if __name__ == "__main__":
    shore(); open(os.path.join(HERE, "north.plan"), "w").write("\n".join(NORTH_PLAN)); arms_more(); split("m11b_frame", "m11b_ports", "m11b", lambda x, y: y < -112)
    write("front", {"a": (NE1, 1), "b": (NE2, 1), "c": (SW, 1), "d": (MID, 1)}, [(524, -49, "medium-electric-pole", "dq"), (92, 161, "medium-electric-pole", "cq"), (496, -127, "big-electric-pole", "aq"), (533, -112, "medium-electric-pole", "bq")])
    write("front_north", {"a": (LAKE, 1), "b": (NORTH, 1), "c": (WEST, 1), "d": (FW, 1)}, [(36, -104, "medium-electric-pole", "dq"), (291, -152, "medium-electric-pole", "aq"), (339, -174, "medium-electric-pole", "bq"), (206, -130, "medium-electric-pole", "cq")])
    fkp("front_east", ["s medium-electric-pole 533,-112", "a big-electric-pole 541,-112", "b big-electric-pole 569,-112", f"p roboport {NE3[0]},{NE3[1]}"], ["s a", "a b"])
    fkp("pocket_b", ["o medium-electric-pole 444,-65", "s medium-electric-pole 439,-58", "a big-electric-pole 445,-56", "b big-electric-pole 445,-28", f"p roboport {P1[0]},{P1[1]}"], ["o s", "s a", "a b"])
    fkp("pocket_c", ["b big-electric-pole 445,-28", "c big-electric-pole 445,-2", "d big-electric-pole 445,23", f"p roboport {P2[0]},{P2[1]}"], ["b c", "c d"])
    fkp("pocket_d", ["b big-electric-pole 445,-28", "c big-electric-pole 471,-17", "d big-electric-pole 493,-5", f"p roboport {P3[0]},{P3[1]}"], ["b c", "c d"])
    open(os.path.join(OUT, "carriers_ask.fkp"), "w").write(f"fkp 3 carriers\ne c buffer-chest 217,185 {buffer([('advanced-circuit', 60)])}\n")
