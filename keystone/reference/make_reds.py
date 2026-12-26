"""Plastic for the launch yard's red circuits, from the north. Home's oil gives less and less; from M11's plastic on (hour 35 of the play from the kit) its two last plants stood full while the yard's red circuits lacked plastic, the processing units went into rocket parts one by one, and the freighter hung over Nauvis for the six hundred that would fetch purple's foundries. Two hands, four chests, two ports: units from 14 to 33 a minute. (A tap on the north's own red circuits did it too, and took the green ones from purple's modules: purple fell to half.) Writes out/plastic_hand.fkp."""
from base import *
LIM = lambda n, k: "connect_to_logistic_network=true logistic_condition='" + '{"comparator":"<","constant":%d,"first_signal":{"name":"%s","type":"item"}}' % (k, n) + "'"
ASK = "request_filters='{\"sections\":[{\"filters\":[{\"comparator\":\"=\",\"count\":80,\"index\":1,\"name\":\"advanced-circuit\",\"quality\":\"normal\"}],\"index\":1}]}'"
ASKP = ASK.replace("advanced-circuit", "plastic-bar").replace('"count":80', '"count":150').replace('\\"count\\":80', '\\"count\\":150')
H = [q for k, x in enumerate((228, 241)) for q in (f"t{k} fast-inserter {x},-207 S {LIM('plastic-bar', 2000)}", f"s{k} passive-provider-chest {x},-208")]
H += [q for k, y in enumerate((104, 113, 129, 138)) for q in (f"c{k} requester-chest 206,{y} {ASKP}", f"i{k} fast-inserter 205,{y} E")]
H += ["ra roboport 206,118", "rb roboport 235,-200"]      # neither end lay in a port's reach
M = [q for k, x in enumerate((131, 134, 135, 140, 143, 144)) for q in (f"c{k} requester-chest {x},75 {ASKP.replace('150', '60')}", f"i{k} long-handed-inserter {x},73 S")]
MALL = ["[ # and for the mall's six red-circuit makers, which feed the blue packs: with home's coal and oil going the blue ones came at ten a minute, then not at all, and the freighter with Gleba's packs waited for nine hundred", "  when have plastic-bar >= 1500 and have requester-chest >= 6", "  paste out/plastic_mall.fkp @0,0 ghosts", "]"]
FIRST = ["[ # plastic from the north for the launch yard's red circuits (make_reds.py)", "  when built m and have requester-chest >= 4 and have roboport >= 2", "  paste out/plastic_hand.fkp @0,0 ghosts", "]"]
if __name__ == "__main__":
    open(os.path.join(OUT, "plastic_hand.fkp"), "w").write("fkp 3 plastic_hand\n" + "".join(f"e {l}\n" for l in H)); assert '"count":150' in ASKP
    open(os.path.join(OUT, "plastic_mall.fkp"), "w").write("fkp 3 plastic_mall\n" + "".join(f"e {l}\n" for l in M)); print(len(H), len(M), "pieces")
