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
if __name__ == "__main__":
    s = open(os.path.join(OUT, "m11b.fkp")).read().split("\n"); t = [l for l in s if not re.match(r"e q\d/m/m electric-mining-drill", l)]; assert len(s) - len(t) == 8
    open(os.path.join(OUT, "m11b_q.fkp"), "w").write("\n".join(t))
    open(os.path.join(OUT, "quarry_big.fkp"), "w").write(f"fkp 3 quarry_big\ne d big-mining-drill 69,-22 S {FAST}\n")
    E = [q for k, x in enumerate((44, 48, 52)) for q in (f"f{k} electric-furnace {x},170", f"i{k} fast-inserter {x - 1},172 S", f"c{k} requester-chest {x - 1},173 {ASK}", f"o{k} fast-inserter {x + 1},172 N {LIM('stone-brick', 1500)}", f"p{k} passive-provider-chest {x + 1},173", f"q{k} medium-electric-pole {x},172")] + ["r medium-electric-pole 55,168", "old medium-electric-pole 57,163"]
    open(os.path.join(OUT, "bricks.fkp"), "w").write("fkp 3 bricks\n" + "".join(f"e {l}\n" for l in E) + "w 0 copper old r\nw 0 copper r q2\nw 0 copper q2 q1\nw 0 copper q1 q0\n"); print(len(E), "pieces")
