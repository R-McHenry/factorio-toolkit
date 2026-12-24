"""The guard for the second half: guard.plan, from the save arms. In a rehearsal home fell between hours 17 and 19 (evolution 0.55, 2,600 biters and spitters an hour, the first big ones): four turrets a stand on plain rounds, nothing in stock to replace them, nothing to mend them.
The arms bench makes piercing rounds once its packs are done (twice the plain round's harm to a big biter); every stand gets four more turrets; the round of refills hands out the better round where a turret is due; firing speed 5."""
from base import *
import make_ring as ring
LATER = ["arms_bricks", "arms_grenades", "arms_walls", "arms_packs", "home_copper", "coal_turn", "labs_more", "pad", "pad_frame", "m10c", "m10c_frame", "m7_home", "mall_more", "rockets", "react", "react_water", "swarm_works", "yard", "yard_frame", "silostore"]
def groups():
    occ = set(ring.occ) | Stands("h15.json").cells
    for n in LATER: occ |= cells(read_layout(os.path.join(OUT, n + ".fkp")))
    out = []
    for f in ("ring.txt", "ring2.txt"):
        for l in open(os.path.join(HERE, "ents", f)).read().split():
            x, y = map(int, l.split(",")); own = rect(x, y, x + 3, y + 3); occ |= own; best = None
            for d in ((5, 0), (-5, 0), (0, 5), (0, -5), (5, 3), (-5, 3), (5, -3), (-5, -3), (3, 5), (-3, 5), (3, -5), (-3, -5), (7, 0), (-7, 0), (0, 7), (0, -7)):
                c = rect(x + d[0], y + d[1], x + d[0] + 3, y + d[1] + 3)
                if not c & occ: best = d; break
            if best: out.append((x + best[0], y + best[1])); occ |= c
            else: print("no room beside", (x, y))
    return out
if __name__ == "__main__":
    G = groups(); K = 4; parts = [G[i::K] for i in range(K)]
    for i, p in enumerate(parts): open(os.path.join(OUT, f"ring_more{i}.fkp"), "w").write(f"fkp 3 ring_more{i}\n" + "".join(f"e s{k}t{j} gun-turret {x + dx},{y + dy}\n" for k, (x, y) in enumerate(p) for j, (dx, dy) in enumerate(((1, 1), (3, 1), (1, 3), (3, 3)))))
    lim = "connect_to_logistic_network=true logistic_condition='{\"comparator\":\"<\",\"constant\":3000,\"first_signal\":{\"name\":\"piercing-rounds-magazine\",\"type\":\"item\"}}'"
    # two makers of piercing rounds of their own, west of the arms bench: its own two never finished their packs while the belt was full, and the guard waited for them past hour 12
    R = [l for k, y in enumerate((120, 126)) for l in [f"m{k} assembling-machine-2 33,{y} recipe=piercing-rounds-magazine", f"o{k} inserter 35,{y} W {lim}", f"c{k} passive-provider-chest 36,{y}"] + [q for i, d in enumerate((-1, 0, 1)) for q in (f"h{k}{i} inserter 31,{y + d} W", f"s{k}{i} steel-chest 30,{y + d}")]]
    open(os.path.join(OUT, "arms_rounds.fkp"), "w").write("fkp 3 arms_rounds\n" + "".join(f"e {l}\n" for l in R + ["p medium-electric-pole 32,123", "q medium-electric-pole 35,123", "old medium-electric-pole 40,122"]) + "w 0 copper p q\nw 0 copper q old\n")
    c = lambda item, n, y: f"  carry {item} {n} in @30,{y} --name steel-chest"
    L = ["# The guard of the second half (written by make_guard.py)", "from m8b",
         "[ # rounds of the better kind, five hundred at a time to a maker", "  p: paste out/arms_rounds.fkp @0,0 ghosts", "  when built p and research military-2"]
    for i in range(24): L += [q for y in (119, 125) for q in ["  when have firearm-magazine >= 700 and have steel-plate >= 250 and have copper-plate >= 500", c("firearm-magazine", 500, y), c("steel-plate", 250, y + 1), c("copper-plate", 500, y + 2), "  at +25m"]]
    L = L[:-1] + ["]", "[ # four turrets more to a stand, a quarter of the ring at a time, as the gun works bring them"]
    for i in range(K): L += [f"  when have gun-turret >= {min(100, 4 * len(parts[i]))}", f"  r{i}: paste out/ring_more{i}.fkp @0,0 ghosts", "  game --file lua/arm.lua -100,-100,360,280 firearm-magazine=12", "  at +25m"]
    L = L[:-1] + ["  save guard", "]", "[ when research physical-projectile-damage-5", "  game --file ../spine/lua/first.lua weapon-shooting-speed-5", "]", "on keep repeat 1m when alert no-research do research weapon-shooting-speed-5", "end +1800m", ""]
    open(os.path.join(HERE, "guard.plan"), "w").write("\n".join(L)); print(len(G), "stands more,", 4 * len(G), "turrets")
