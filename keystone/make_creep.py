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
def attack(tag, port, guard, stands):
    """A port with its guard, then stand after stand at the nests, each while the one before still shoots; all but the guard come down again."""
    out = [f"  {tag}p: paste out/{port}.fkp @0,0 ghosts force"] + (stand(tag + "g", *guard, 20, "stays") if guard else []) + [f"  when built {tag}p" + (f" and built {tag}g" if guard else "")]
    for i, s in enumerate(stands): out += stand(f"{tag}{i}", *s, 20) + [f"  when built {tag}{i}", "  at +90s", f"  game --file lua/arm.lua {s[0] - 1},{s[1] - 1},{s[0] + 7},{s[1] + 5} firearm-magazine=20 below=8", "  at +60s"]
    return out + [f"  decon {x - 1},{y - 1},{x + 6},{y + 4}" for x, y in stands]
opening = ["[ # the way there is taken step by step (written by make_creep.py): near ports, the cluster at 390,3, far ports and their stands, the cluster at 480,-45; then the mine", "  n: paste out/m3_ports_near.fkp @0,0 ghosts force", "  wire @298,-69 medium-electric-pole @305,-71 big-electric-pole copper      # M1's last pole to the first big one"] + stand("o0", 352, -60, 20) + ["  when built n and built o0"] + attack("a", "creep_a", (356, -27), [(361, -3), (376, -3)]) + \
    ["  r: paste out/m3_ports_far.fkp @0,0 ghosts force", "  save m3r", "  at +2m", "  wire @523,-136 medium-electric-pole @532,-136 medium-electric-pole copper      # the compile joins the far port by a pole only that port can build"] + [l for k, (x, y) in FAR.items() for l in stand(k, x, y, 8)] + ["  when built r and " + " and ".join("built " + k for k in FAR)] + attack("b", "creep_b", None, [(478, -78), (478, -62)]) + ["  save m3g", "  l: paste out/m3_long.fkp @0,0 ghosts force", "  m: paste out/m3_mine.fkp @0,0 ghosts force", "  when built s and built l and built m and built r",
    "  decon 191,16,191,17                       # M1's near coal hands this row of furnaces over to the far coal: last, or they stand cold", "  at +20s", "  paste out/m3_hop.fkp @0,0 ghosts force", "  at +20s", "  save m3b", "]"]
if __name__ == "__main__":
    q = os.path.join(HERE, "m3.plan"); t = open(q).read()
    t = re.sub(r"\[ # the way there.*?\n\]\n", "", t, flags=re.S); t = re.sub(r"\[ r: paste out/m3_ports.*?\n\]\n", "", t, flags=re.S); t = re.sub(r"\[ when built r  .*?\n\]\n", "", t, flags=re.S); t = t.replace("s: paste out/m3_smelt.fkp @0,0 ghosts force\n", "")
    i = t.index("on keep"); open(q, "w").write(t[:i] + "s: paste out/m3_smelt.fkp @0,0 ghosts force\n" + "\n".join(opening) + "\n" + t[i:])
    # M8b's ground: the cluster at 480,-45 lies beside it. Three stands, a step nearer each time, and they stay up while the rest is built further off
    q = os.path.join(HERE, "m8.plan"); t = open(q).read(); t = re.sub(r"\[ # creep.*?\n\]\n", "", t, flags=re.S)
    near = ["  # creep: the nests at 480,-45 first, from the port M3 left at 488,-100 (written by make_creep.py)"] + stand("e0", 478, -78, 20) + ["  when built e0"] + stand("e1", 478, -64, 25) + ["  when built e1", "  at +2m"] + stand("e2", 470, -54, 25) + ["  when built e2", "  at +3m", "  game --file lua/arm.lua 469,-79,486,-48 firearm-magazine=25 below=12", "  at +3m", "  game --file lua/foelist.lua 440,-100,560,0", "  decon 477,-79,484,-74", "  decon 477,-65,484,-60", "  decon 469,-55,476,-50", "  at +1m", "  save m8c", "  # end of the creep"]
    t = re.sub(r"  # creep:.*?  # end of the creep\n", "", t, flags=re.S).replace("[ r: paste", "[ l: paste out/m8_trunk.fkp @0,0 ghosts force\n  r: paste") if "[ r: paste" in t else re.sub(r"  # creep:.*?  # end of the creep\n", "", t, flags=re.S)
    t = t.replace("  l: paste out/m8_trunk.fkp @0,0 ghosts force\n", "")
    open(q, "w").write(t.replace("  r: paste out/m8_ports", "\n".join(near) + "\n  r: paste out/m8_ports", 1))
