"""Red circuits for the processing units, from the north. Home's oil runs out by hour 60: its two plastic makers got no gas, the red circuits no plastic, the units came at 14 a minute, and the silos, which launch what flies to four planets, waited for them. M11's coal makes four times the plastic it uses, and two of its red-circuit plants stood full. A hand on each fills a chest; carriers bring them to a chest beside each of the four units' plants. Writes out/reds.fkp.
And before purple there are no such plants: from M11's plastic on (hour 35 of the play from the kit) its two last plants stand full while the launch yard's red circuits lack plastic, the units go into rocket parts one by one, and the freighter hangs over Nauvis for the six hundred that would fetch purple's foundries. So plastic flies first: out/plastic_hand.fkp."""
from base import *
LIM = lambda n, k: "connect_to_logistic_network=true logistic_condition='" + '{"comparator":"<","constant":%d,"first_signal":{"name":"%s","type":"item"}}' % (k, n) + "'"
ASK = "request_filters='{\"sections\":[{\"filters\":[{\"comparator\":\"=\",\"count\":80,\"index\":1,\"name\":\"advanced-circuit\",\"quality\":\"normal\"}],\"index\":1}]}'"
E = [q for k, x in enumerate((126, 136)) for q in (f"t{k} fast-inserter {x},-95 S {LIM('advanced-circuit', 3000)}", f"s{k} passive-provider-chest {x},-96")]
W = []
for k, (y, old) in enumerate(((102, 107), (111, 107), (127, 132), (136, 132))):
    E += [f"c{k} requester-chest 217,{y} {ASK}", f"i{k} fast-inserter 216,{y} E", f"p{k} medium-electric-pole 216,{y + 1}"] + ([f"o{k} medium-electric-pole 214,{old}"] if k % 2 == 0 else [])
    W.append(f"w 0 copper p{k} o{k - k % 2}")
ASKP = ASK.replace("advanced-circuit", "plastic-bar").replace('"count":80', '"count":150').replace('\\"count\\":80', '\\"count\\":150')
H = [q for k, x in enumerate((228, 241)) for q in (f"t{k} fast-inserter {x},-207 S {LIM('plastic-bar', 2000)}", f"s{k} passive-provider-chest {x},-208")]
H += [q for k, y in enumerate((104, 113, 129, 138)) for q in (f"c{k} requester-chest 206,{y} {ASKP}", f"i{k} fast-inserter 205,{y} E")]
H += ["ra roboport 206,118", "rb roboport 235,-200"]      # neither end lay in a port's reach
FIRST = ["[ # plastic from the north for the launch yard's red circuits (make_reds.py)", "  when built m and have requester-chest >= 4 and have roboport >= 2", "  paste out/plastic_hand.fkp @0,0 ghosts", "]"]
SHUT = ["[ # and shut again: these two plants share their green circuits with purple's modules, which fell to half; plastic does the same for the yard", "  when finished @56,-106 >= 20", "  game --file ../spine/lua/limit.lua 126,-95 50", "  game --file ../spine/lua/limit.lua 136,-95 50", "]"]
PLAN = ["[ # red circuits from the north for the processing units (make_reds.py)", "  when finished @56,-106 >= 5", "  paste out/reds.fkp @0,0 ghosts", "]"]
if __name__ == "__main__":
    open(os.path.join(OUT, "plastic_hand.fkp"), "w").write("fkp 3 plastic_hand\n" + "".join(f"e {l}\n" for l in H)); assert '"count":150' in ASKP
    open(os.path.join(OUT, "reds.fkp"), "w").write("fkp 3 reds\n" + "".join(f"e {l}\n" for l in E) + "\n".join(W) + "\n"); print(len(E), "pieces")
