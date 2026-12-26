"""Stone, which ran out at hour 60 of the play from the kit with purple, concrete and the military packs still wanting some fifty thousand. Two things:
- purple's quarry is one big drill with four speed modules in place of M11b's eight small ones: 5.4 a second, half of it out of the ground, and it reaches under the belts: 70,000 at hour 31 are 170,000 to it;
- what raw stone the robots bring home lies in store for nobody (7,900 then): three furnaces by carrier make bricks of it, for the concrete, the walls and whoever asks.
Writes out/m11b_q.fkp, quarry_big.fkp, bricks.fkp."""
import re
from base import *
LIM = lambda n, k: "connect_to_logistic_network=true logistic_condition='" + '{"comparator":"<","constant":%d,"first_signal":{"name":"%s","type":"item"}}' % (k, n) + "'"
FAST = "items='[{\"id\":{\"name\":\"speed-module\"},\"items\":{\"in_inventory\":[" + ",".join('{"inventory":2,"stack":%d}' % k for k in range(4)) + "]}}]'"
ASK = "request_filters='{\"sections\":[{\"filters\":[{\"comparator\":\"=\",\"count\":100,\"index\":1,\"name\":\"stone\",\"quality\":\"normal\"}],\"index\":1}]}'"
PLAN = ["[ # raw stone out of the store into bricks (make_stone.py)", "  when have electric-furnace >= 3 and have requester-chest >= 3", "  paste out/bricks.fkp @0,0 ghosts", "]"]
TWO = ["[ # purple's second quarry (make_stone.py)", "  when built nc_m and have big-mining-drill >= 1 and have speed-module >= 4", "  paste out/quarry_two.fkp @0,0 ghosts force", "]"]
# and it waited for the north copper's four drills, which waited for the freighter, which waited for purple, which waited for stone: so with the first drill there is
TWO_ = ["[ when built b and have big-mining-drill >= 1 and have speed-module >= 4", "  at +1h", "  when have big-mining-drill >= 1", "  paste out/quarry_two.fkp @0,0 ghosts force", "]"]
if __name__ == "__main__":
    s = open(os.path.join(OUT, "m11b.fkp")).read().split("\n"); t = [l for l in s if not re.match(r"e q\d/m/m electric-mining-drill", l)]; assert len(s) - len(t) == 8
    # two thousand purple in store and no more: uncounted they came to ten thousand by hour 84, three times what is studied with them, and with them went all of home's stone
    k = t.index("e st/l/h fast-inserter 34,-107"); t[k] += " " + LIM("production-science-pack", 2000)
    open(os.path.join(OUT, "m11b_q.fkp"), "w").write("\n".join(t))
    open(os.path.join(OUT, "quarry_big.fkp"), "w").write(f"fkp 3 quarry_big\ne d big-mining-drill 69,-22 S {FAST}\n")
    # the first one's ground was empty at hour 64: a second among the old starter furnaces, its stone under the belt of row -15 and into the same belt; and a hand that keeps three thousand in store, for with none left at hour 82 no brick and no concrete was made and Albatross waited for a thousand
    open(os.path.join(OUT, "quarry_two.fkp"), "w").write(f"fkp 3 quarry_two\ne d big-mining-drill 69,-11 N {FAST}\ne u underground-belt 69,-14 N ug=in\ne v underground-belt 69,-16 N ug=out\ne w transport-belt 69,-17 N\ne x transport-belt 69,-18 N\ne p medium-electric-pole 72,-14\ne q medium-electric-pole 69,-7\ne r medium-electric-pole 74,-11\ne s medium-electric-pole 70,-17\ne t small-electric-pole 69,-3\ne i inserter 72,-18 N {LIM('stone', 3000)}\ne c passive-provider-chest 72,-17\nw 0 copper s p\nw 0 copper p r\nw 0 copper r q\nw 0 copper q t\n")
    E = [q for k, x in enumerate((44, 48, 52)) for q in (f"f{k} electric-furnace {x},170", f"i{k} fast-inserter {x - 1},172 S", f"c{k} requester-chest {x - 1},173 {ASK}", f"o{k} fast-inserter {x + 1},172 N {LIM('stone-brick', 1500)}", f"p{k} passive-provider-chest {x + 1},173", f"q{k} medium-electric-pole {x},172")] + ["r medium-electric-pole 55,168", "old medium-electric-pole 57,163"]
    open(os.path.join(OUT, "bricks.fkp"), "w").write("fkp 3 bricks\n" + "".join(f"e {l}\n" for l in E) + "w 0 copper old r\nw 0 copper r q2\nw 0 copper q2 q1\nw 0 copper q1 q0\n"); print(len(E), "pieces")
