"""Home guarded by ground and mines instead of guns alone. The works that make them (out/mineworks.fkp, beside the silo works' water: a plant for explosives, two benches, three chests robots fill, a port of its own), the ports further out (out/south_out.fkp), and out/sown.lua, the open ground round everything that ever stands, one mine to four cells, by region.
Measured (lab/mines.md): a nest of fourteen that ground down 340 turrets an hour, and that a strike by turret stands could not take for two hundred, fell to 193 mines in eight minutes; nothing has settled on sown ground since. In all three plays no spawner stood in smoke: turrets die only where a nest has settled within some 45 cells."""
import os
from collections import deque
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "out"); read = lambda n: open(os.path.join(HERE, "ents", n)).read().split()
ask = lambda goods: "request_filters='{\"sections\":[{\"filters\":[" + ",".join('{"comparator":"=","count":%d,"index":%d,"name":"%s","quality":"normal"}' % (n, i + 1, g) for i, (g, n) in enumerate(goods)) + "],\"index\":1}]}'"
STORE = 2000      # what lies ready
LIM = "connect_to_logistic_network=true logistic_condition='{\"comparator\":\"<\",\"constant\":%d,\"first_signal\":{\"name\":\"land-mine\",\"type\":\"item\"}}'" % STORE
TAP = "connect_to_logistic_network=true logistic_condition='{\"comparator\":\"<\",\"constant\":400,\"first_signal\":{\"name\":\"sulfur\",\"type\":\"item\"}}'"      # as in Gleba's rockets (make_gleba.py): the same two pieces
def works():
    E = [f"w{x} pipe {x},30" for x in [*range(67, 73), *range(84, 90)]] + ["g0 pipe-to-ground 73,30 W", "g1 pipe-to-ground 83,30 E", "x chemical-plant 90,32 recipe=explosives", "xi inserter 90,34 S", "xc requester-chest 90,35 " + ask([("sulfur", 50), ("coal", 50)])]
    for t, x, hand, face, si, so in (("a", 86, 88, "E", 87, 85), ("b", 94, 92, "W", 95, 93)):
        E += [f"{t}m assembling-machine-2 {x},32 recipe=land-mine", f"{t}h inserter {hand},32 {face}", f"{t}i inserter {si},34 S", f"{t}c requester-chest {si},35 " + ask([("steel-plate", 50)]), f"{t}o inserter {so},34 N {LIM}", f"{t}p passive-provider-chest {so},35"]
    E += ["old medium-electric-pole 65,35", "p medium-electric-pole 73,34", "q medium-electric-pole 82,34", "r medium-electric-pole 88,34", "s medium-electric-pole 92,34", "u medium-electric-pole 87,39", "port roboport 90,40", "t inserter 59,31 W " + TAP, "tc passive-provider-chest 60,31"]
    W = [("old", "p"), ("p", "q"), ("q", "r"), ("r", "s"), ("r", "u")]
    open(os.path.join(OUT, "mineworks.fkp"), "w").write("fkp 3 mineworks\n" + "".join(f"e {l}\n" for l in E) + "".join(f"w 0 copper {a} {b}\n" for a, b in W))
def coaltap():
    """The works' coal came out of what decon had left in store and a mall belt that ran dry: from hour 50 no mine was made. A hand of its own at the coal belt beside them."""
    lim = "connect_to_logistic_network=true logistic_condition='{\"comparator\":\"<\",\"constant\":400,\"first_signal\":{\"name\":\"coal\",\"type\":\"item\"}}'"
    open(os.path.join(OUT, "coaltap.fkp"), "w").write(f"fkp 3 coaltap\ne o medium-electric-pole 86,43\ne a medium-electric-pole 88,47\ne b medium-electric-pole 88,53\ne i inserter 88,56 S {lim}\ne c passive-provider-chest 88,55\nw 0 copper o a\nw 0 copper a b\n")
# (the first hand's belt came from home's pit, and that was dug out at hour 66: another at the far coal's belt, whose one lane is plates)
def coaltap2():
    lim = "connect_to_logistic_network=true logistic_condition='{\"comparator\":\"<\",\"constant\":400,\"first_signal\":{\"name\":\"coal\",\"type\":\"item\"}}'"
    flt = "filters='[{\"comparator\":\"=\",\"index\":1,\"name\":\"coal\",\"quality\":\"normal\"}]' use_filters=true"
    open(os.path.join(OUT, "coaltap2.fkp"), "w").write(f"fkp 3 coaltap2\ne o medium-electric-pole 110,40\ne a medium-electric-pole 104,40\ne i inserter 105,38 E {flt} {lim}\ne c passive-provider-chest 104,38\nw 0 copper o a\n")
COAL2 = ["[ when built gleba_rw and have passive-provider-chest >= 1", "  paste out/coaltap2.fkp @0,0 ghosts", "]"]
COAL = ["[ when built gleba_rw and have passive-provider-chest >= 1      # coal for the mines (make_mines.py)", "  paste out/coaltap.fkp @0,0 ghosts", "]"]
def concrete():
    """Concrete kept in store. Every load for a planet counted on what one bench had been given bricks for, less what others took meanwhile: Vulcanus' ship stood for 177, Fulgora's for 31. Its water comes from the mine works'."""
    lim = "connect_to_logistic_network=true logistic_condition='{\"comparator\":\"<\",\"constant\":1500,\"first_signal\":{\"name\":\"concrete\",\"type\":\"item\"}}'"
    E = ["w0 pipe 84,30", "g0 pipe-to-ground 84,31 N", "g1 pipe-to-ground 84,39 S"] + [f"w{x} pipe {x},40" for x in (84, 83, 82, 81)] + ["m assembling-machine-2 81,42 recipe=concrete", "i inserter 79,42 W", "c requester-chest 78,42 " + ask([("stone-brick", 50), ("iron-ore", 20)]), "o inserter 83,42 W " + lim, "p passive-provider-chest 84,42", "q medium-electric-pole 82,34", "r medium-electric-pole 80,40"]
    open(os.path.join(OUT, "concreteworks.fkp"), "w").write("fkp 3 concreteworks\n" + "".join(f"e {l}\n" for l in E) + "w 0 copper q r\n")
# two ports further out, over the ground from which the nests shot home's south line
SOUTH = [(43, 193), (14, 194)]
def south(): open(os.path.join(OUT, "south_out.fkp"), "w").write("fkp 3 south_out\ne s medium-electric-pole 65,162\ne a big-electric-pole 64,170\ne b big-electric-pole 46,192\ne c big-electric-pole 17,193\n" + "".join(f"e p{k} roboport {x},{y}\n" for k, (x, y) in enumerate(SOUTH)) + "w 0 copper s a\nw 0 copper a b\nw 0 copper b c\n")
# where a nest leant on the edge of the sown ground it ate a thousand mines and a hundred builders an hour: a port further out there, and its nests are in reach (sites: lua/outpost.lua)
MORE = {"out_w": ((196, 266), "s medium-electric-pole 190,237|a big-electric-pole 191,244|b big-electric-pole 193,266"), "out_x": ((300, 214), "s medium-electric-pole 294,184|a big-electric-pole 297,191|b big-electric-pole 297,214"),
        "out_e": ((541, -3), "s medium-electric-pole 527,-46|a big-electric-pole 529,-39|b big-electric-pole 536,-12|c big-electric-pole 538,-3"), "out_f": ((612, -114), "s big-electric-pole 569,-112|a big-electric-pole 596,-113|b big-electric-pole 609,-114"),
        "out_n": ((162, -190), "s medium-electric-pole 201,-184|a big-electric-pole 195,-185|b big-electric-pole 167,-190|c big-electric-pole 165,-190"),
        "out_y": ((350, 212), "s big-electric-pole 353,168|a big-electric-pole 353,195|b big-electric-pole 353,212"), "out_g": ((488, -174), "s big-electric-pole 496,-127|a big-electric-pole 493,-154|b big-electric-pole 491,-174")}
def more():
    for n, ((x, y), poles) in MORE.items():
        P = poles.split("|"); T = [q.split()[0] for q in P]
        open(os.path.join(OUT, n + ".fkp"), "w").write(f"fkp 3 {n}\n" + "".join(f"e {q}\n" for q in P) + f"e p roboport {x},{y}\n" + "".join(f"w 0 copper {a} {b}\n" for a, b in zip(T, T[1:])))
# the regions: a point belongs to its nearest port's
def region(p):
    x, y = p
    return "south" if y > 85 and x < 130 else "wells" if y > 85 else "east" if x > 430 else "north" if y < -55 else "home"
# The field ends twenty cells short of what the robots reach (REACH 55). Sown to the very limit, as at first, nests sat down 8 to 18 cells beyond the last mine where no builder could get at them, and their idlers ate 3,600 mines and two hundred builders an hour from hour 20 on; in the free strip a new nest costs four mines at the next hour's look.
def sown(near=12, step=4, reach=36, name="sown", but=()):
    """Points out in the open, NEAR cells from anything that ever stands there (three plays' late bases, ents/late_base.txt), 3 from poles, ports and guns, within reach of a port; what lies shut in between the works is left alone."""
    L = {tuple(map(int, q[1:].split(","))): q[0] for q in read("late_base.txt")}; ports = [tuple(map(int, q.split(","))) for q in read("ports_h15.txt")] + SOUTH + [q for n, (q, _) in MORE.items() if n not in but]
    for x, y in SOUTH + [(64, 170), (46, 192), (17, 193)] + [q for n, (q, _) in MORE.items() if n not in but] + [tuple(map(int, l.split()[2].split(","))) for n, (_, w) in MORE.items() if n not in but for l in w.split("|")]: L[x // 2, y // 2] = "r"
    def grow(S, r): return {(x + a, y + b) for x, y in S for a in range(-r, r + 1) for b in range(-r, r + 1) if a * a + b * b <= r * r}
    shut = grow({k for k, v in L.items() if v == "b"}, near // 2) | grow(set(L), 1); X0, X1, Y0, Y1 = -80, 360, -170, 200; out = {(X0, Y0)}; q = deque(out)
    while q:
        x, y = q.popleft()
        for c in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if X0 <= c[0] <= X1 and Y0 <= c[1] <= Y1 and c not in out and c not in shut: out.add(c); q.append(c)
    R = {}
    for y in range(2 * Y0, 2 * Y1, step):
        for x in range(2 * X0, 2 * X1, step):
            if (x // 2, y // 2) not in out: continue
            p = min(ports, key=lambda p: max(abs(x - p[0]), abs(y - p[1])))
            if max(abs(x - p[0]), abs(y - p[1])) <= reach: R.setdefault(region(p), {}).setdefault(y, []).append(x)
    body = open(os.path.join(HERE, "lua", "sow.lua")).read()
    open(os.path.join(OUT, name + ".lua"), "w").write("local SOWN = {" + ", ".join(f'{r} = {{' + ", ".join(f"[{y}] = {{{','.join(map(str, xs))}}}" for y, xs in sorted(d.items())) + "}" for r, d in sorted(R.items())) + "}\n" + body)
    return {r: sum(map(len, d.values())) for r, d in R.items()}
def clear(port, times=3, reach=55):
    """Every nest and worm the port's robots reach, by mines laid beside it."""
    return ["  when have land-mine >= 100"] + [l for k in range(times) for l in ((["  at +3m"] if k else []) + [f"  game --file lua/sow.lua nest port={port[0]},{port[1]} reach={reach} each=4 most=200"])]
def sow(region, n, name="sown"): return ["  at +5m", f"  when have land-mine >= {n}", f"  game --file out/{name}.lua sown {region}"]
WORKS = ["[ when research logistic-system      # mines: ground nobody settles on (make_mines.py)", "  game --file ../spine/lua/first.lua explosives land-mine      # nothing more: a study that wants military packs stops all labs once nobody makes them; stronger-explosives-2 at the queue head held them for eleven hours", "]",
         "[ when research logistic-system and have requester-chest >= 3 and have roboport >= 1 and have chemical-plant >= 1", "  mw: paste out/mineworks.fkp @0,0 ghosts", "]"]
def out(*names): return [l for n in names for l in ("  when have roboport >= 1 and have big-electric-pole >= 3", f"  {n}: paste out/{n}.fkp @0,0 ghosts force", f"  when built {n}")]
HOMES, WELLS, EAST = [(62, 165), (88, 165)], [(194, 224), (258, 176), (302, 172)], [(528, -48), (493, -128), (572, -112)]
all_ = lambda P, t: [l for p in P for l in clear(p, t)]
at = lambda n: MORE[n][0]
# in order of what each has cost: home's south, the wells, the far mines, the north
TAKE = clear(HOMES[0]) + out("south_out") + all_(SOUTH, 3) + clear(HOMES[1], 1) + sow("south", 400) + all_(WELLS, 2) + out("out_w", "out_x", "out_y") + clear(at("out_w")) + clear(at("out_x")) + clear(at("out_y")) + sow("wells", 500) \
     + all_(EAST, 2) + out("out_e", "out_f", "out_g") + clear(at("out_e")) + clear(at("out_f")) + clear(at("out_g")) + sow("east", 600) + clear((205, -176), 2) + out("out_n") + clear(at("out_n")) + sow("north", 400) + sow("home", 300)
# and again at set hours, to the run's end: what has settled in reach since, and every third time the field itself
AGAIN = ["[ when built sv_struck      # a look every quarter of an hour over the held ground: hourly ones met fourteen nests at once, and those cost three hundred builders (make_mines.py)"] + [l for k in range(480) for l in ["  at +15m", "  game --file lua/mineround{}.lua most=300".format("2" if k >= 256 else "")] + (["  game --file out/sown.lua sown all"] if k % 12 == 11 else [])] + ["]"]
# the corner north-east of the refineries: its two gun posts stood 40 cells from a dozen nests no port reached, and one or two guns an hour went there; from hour 48 thirty. Apart from MORE, for out/sown.lua is of an early hour and a change to it sends every play back there.
CORNER = (252, -228)
def corner(): open(os.path.join(OUT, "out_h.fkp"), "w").write("fkp 3 out_h\ne s medium-electric-pole 238,-212\ne a big-electric-pole 242,-217\ne b big-electric-pole 249,-228\ne p roboport 252,-228\ne h roboport 235,-200\nw 0 copper s a\nw 0 copper a b\n")
CORNER_ = ["[ when built sv_struck and built north_n4 and have roboport >= 2 and have big-electric-pole >= 2      # (make_mines.py)", "  oh: paste out/out_h.fkp @0,0 ghosts force", "  at +2m"] + clear(CORNER) + ["  at +5m", "  when have land-mine >= 400", "  game --file lua/sow.lua field 218,-262,288,-238 step=4", "  game --file lua/sow.lua field 274,-236,288,-222 step=4", "  game --file lua/sow.lua field 204,-262,216,-228 step=4", "]"]
CONCRETE = ["[ when built mw and built sv_struck and have requester-chest >= 1      # (make_mines.py)", "  paste out/concreteworks.fkp @0,0 ghosts", "]"]
if __name__ == "__main__":
    works(); concrete(); coaltap(); coaltap2(); south(); more(); corner(); print(sown())
