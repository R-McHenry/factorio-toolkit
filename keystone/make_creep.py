"""How M3 takes its ground without a spider: roboports and stands of twelve turrets, each step from the ground the last one holds. Splits M3's ports into near and far, writes the two attacks' poles and ports, and the opening of m3.plan."""
import re
from base import *
P = open(os.path.join(OUT, "m3_ports.fkp")).read().split("\n")
def part(name, want):
    L = [l for l in P if not l.startswith(("e ", "w ")) and l]; E = [l for l in P if l.startswith("e ") and want(int(l.split()[3].split(",")[0]))]; keys = {l.split()[1] for l in E}
    open(os.path.join(OUT, name + ".fkp"), "w").write("\n".join(L + [l for l in P if l.startswith("w ") and set(l.split()[3:5]) <= keys] + E) + "\n"); print(name, len(E))
part("m3_ports_near", lambda x: x <= 352); part("m3_ports_far", lambda x: x > 352)
write = lambda n, L, W=(): open(os.path.join(OUT, n + ".fkp"), "w").write(f"fkp 3 {n}\n" + "".join(f"e {l}\n" for l in L) + "".join(f"w 0 copper {w}\n" for w in W))
write("creep_a", ["m big-electric-pole 351,-70", "a big-electric-pole 344,-44", "b big-electric-pole 349,-30", "r roboport 352,-30"], ["m a", "a b"])
write("creep_b", ["m big-electric-pole 496,-127", "a big-electric-pole 484,-117", "b big-electric-pole 484,-107", "c big-electric-pole 486,-103", "r roboport 488,-100"], ["m a", "a b", "b c"])
stand = lambda k, x, y, n=15, note="": [f"  {k}: paste out/guns12.fkp @{x},{y} ghosts force" + (f"      # {note}" if note else ""), f"  game --file lua/arm.lua {x - 1},{y - 1},{x + 7},{y + 5} firearm-magazine={n}"]
FAR = {"k0": (564, -158), "k1": (564, -140), "k2": (562, -122), "k3": (544, -108), "k4": (530, -172), "k5": (508, -160), "c0": (364, -155), "c1": (392, -170), "c2": (422, -150), "c3": (380, -128), "o1": (396, -60), "o2": (454, -125), "o3": (502, -114)}
DEPOT = {"a": [(351, -34), (352, -34)], "b": [(490, -105), (491, -105)], "c": [(525, -45), (526, -45)]}
for t_, c_ in DEPOT.items(): write("depot_" + t_, [f"{k} passive-provider-chest {x},{y}" for k, (x, y) in zip("tr", c_)])
A_GUARD = (356, -27)
SOUTH = [(456, -50), (484, -46), (510, -43), (538, -45), (564, -60)]      # M8b's south side: eleven nests 80 cells off came at hour 8.6 and took half of it
# every stand the plan wants to keep: R1's (the iron mines' and the ring's), the way's own, the far ones. What comes back from an attack is not to take them along
STANDS = [(int(x), int(y), *((8, 6) if n == "12" else (4, 4))) for n, x, y in re.findall(r"paste out/guns(12|4)\.fkp @(-?\d+),(-?\d+)", open(os.path.join(HERE, "r1.plan")).read())] + [(352, -60, 8, 6), (286, -83, 8, 6)] + [(x, y, 8, 6) for x, y in SOUTH] + [(x, y, 8, 6) for x, y in FAR.values()]
def depot(tag): return ["  when have passive-provider-chest >= 2", f"  {tag}d: paste out/depot_{tag}.fkp @0,0 ghosts force", f"  when built {tag}d"]
def strike(tag, port, blocks=3):
    """From a port with a depot of turrets and rounds beside it (one by one from the base's store they are shot as they come): blocks of twelve at once where the nests are when the order is given (lua/creep.lua). The robots are to have nothing else to do in these minutes."""
    (tx, ty), (rx, ry) = DEPOT[tag]; name, n = "--name passive-provider-chest", 12 * blocks
    return [f"  when have gun-turret >= {n} and have firearm-magazine >= {17 * n}", f"  carry gun-turret {n} in @{tx},{ty} {name}", f"  carry firearm-magazine {17 * n} in @{rx},{ry} {name}", "  at +2m", f"  game --file lua/creep.lua go port={port[0]},{port[1]} blocks={blocks} rounds=16", "  at +3m"]
def home(tag, port, guard=None):
    """What stands round the port comes back, all but the plan's own stands."""
    (tx, ty), (rx, ry) = DEPOT[tag]; keep = ";".join("%d,%d,%d,%d" % (x - 1, y - 1, x + w, y + h) for x, y, w, h in STANDS + ([(*guard, 8, 6)] if guard else []) if abs(x - port[0]) < 72 and abs(y - port[1]) < 72) or "0,0,0,0"
    return [f"  game --file lua/creep.lua back port={port[0]},{port[1]} keep={keep}", f"  decon {tx},{ty},{rx},{ry}"]
PA, PB = (352, -30), (488, -100)
way = ["[ # the way there is taken step by step (written by make_creep.py): near ports, the cluster at 390,3, far ports and their stands; then the mine", "  n: paste out/m3_ports_near.fkp @0,0 ghosts force", "  wire @298,-69 medium-electric-pole @305,-71 big-electric-pole copper      # M1's last pole to the first big one"]
way += stand("o0", 352, -60, 20) + stand("o9", 286, -83, 25, "every raid out of the north comes down on the belts here, between the mine's two stands") + ["  when built n and built o0", "  ap: paste out/creep_a.fkp @0,0 ghosts force"] + stand("ag", *A_GUARD, 20, "stays") + ["  when built ap and built ag"] + depot("a") + strike("a", PA, 5) + strike("a", PA) + home("a", PA, A_GUARD)
way += ["  r: paste out/m3_ports_far.fkp @0,0 ghosts force", "  save m3r", "  at +2m", "  wire @523,-136 medium-electric-pole @532,-136 medium-electric-pole copper      # the compile joins the far port by a pole only that port can build",
    "  when built r      # the cluster at 480,-45 before the stands and the mine: robots on their way there fly over it, eight a minute were lost; and with the mine's belts in hand they brought the turrets one by one", "  bp: paste out/creep_b.fkp @0,0 ghosts force", "  when built bp"] + depot("b") + strike("b", PB, 5) + home("b", PB)
way += [l for k, (x, y) in FAR.items() for l in stand(k, x, y, 8)] + ["  at +1s", "  save m3g", "  l: paste out/m3_long.fkp @0,0 ghosts force", "  m: paste out/m3_mine.fkp @0,0 ghosts force", "  when built s and built l and built m and built r",
    "  decon 191,16,191,17                       # M1's near coal hands this row of furnaces over to the far coal: last, or they stand cold", "  at +20s", "  paste out/m3_hop.fkp @0,0 ghosts force", "  at +20s", "  save m3b",
    "  decon 153,61,153,61                       # home's red circuits stood for want of 1.5 copper a second, and blue packs came at 5 a minute instead of 30: a branch off the far copper", "  at +10s", "  paste out/home_copper.fkp @0,0 ghosts", "]"]
# the cluster at 480,-45, beside M8b's ground, while the mine is built: at hour 6 it is four nests, at hour 8 it cost 110 turrets
beside = ["[ when built m                             # (written by make_creep.py)"] + ["  at +1s", "  save m3n", "]"]
# M8b's south: a port on the works' own poles, two strikes at the nests there, five stands that stay
write("creep_c", ["m medium-electric-pole 517,-65", "a medium-electric-pole 517,-57", "b medium-electric-pole 518,-49", "c medium-electric-pole 524,-49", "r roboport 528,-48"], ["m a", "a b", "b c"])
PC = (528, -48)
south = ["  # south (written by make_creep.py)", "  cp: paste out/creep_c.fkp @0,0 ghosts force", "  when built cp"] + depot("c") + strike("c", PC, 5) + ["  so: game --file lua/around.lua 528,-30 60", "  # end of south"]
later = ["[ when done so                             # (written by make_creep.py) the second strike and the stands, while the works go up"] + strike("c", PC, 4) + home("c", PC) + [l for k, (x, y) in enumerate(SOUTH) for l in stand(f"sg{k}", x, y, 12)] + ["]"]
if __name__ == "__main__":
    q = os.path.join(HERE, "m8.plan"); t = open(q).read()
    t = re.sub(r"\[ when done so  .*?\n\]\n", "", re.sub(r"  # south .*?  # end of south\n", "", t, flags=re.S), flags=re.S)
    t = t.replace("  when built r\n", "  when built r\n" + "\n".join(south) + "\n", 1); i = t.index("on keep"); open(q, "w").write(t[:i] + "\n".join(later) + "\n" + t[i:])
    q = os.path.join(HERE, "m3.plan"); t = open(q).read()
    for cut in (r"\[ # the way there.*?\n\]\n", r"\[ when built (?:b[pq]|r|m)  .*?\n\]\n"): t = re.sub(cut, "", t, flags=re.S)
    t = t.replace("s: paste out/m3_smelt.fkp @0,0 ghosts force\n", ""); i = t.index("on keep")
    open(q, "w").write(t[:i] + "s: paste out/m3_smelt.fkp @0,0 ghosts force\n" + "\n".join(way + beside) + "\n" + t[i:])
