"""M11c: yellow science, six benches the robots feed, 36 packs a minute; its robot frames come from a tap at each frame maker of the two robot works, which stand idle once the robots are made. On h17.json beside M11b."""
from base import *
from make_m7 import LIM
ASK = lambda **q: "request_filters='{\"sections\":[{\"filters\":[" + ",".join('{"comparator":"=","count":%d,"index":%d,"name":"%s","quality":"normal"}' % (n, i + 1, k.replace("_", "-")) for i, (k, n) in enumerate(q.items())) + "],\"index\":1}]}'"
E = []
for i in range(6):
    x = 171 + 3 * i
    E += [f"m{i}: assembling-machine-2 {x},-52 recipe=utility-science-pack", f"a{i}: fast-inserter {x - 1},-50 S", f"o{i}: inserter {x + 1},-50 N {LIM('utility-science-pack', 2000)}", f"r{i}: requester-chest {x - 1},-49 {ASK(processing_unit=8, low_density_structure=12, flying_robot_frame=4)}", f"p{i}: passive-provider-chest {x + 1},-49", f"q{i}: medium-electric-pole {x},-50"]
for i, (x, y) in enumerate([(153, -48), (153, -41), (153, -33), (209, 187), (209, 195), (209, 203)]):
    E += [f"t{i}: inserter {x},{y} W {LIM('flying-robot-frame', 200)}", f"u{i}: passive-provider-chest {x + 1},{y}"]
ent("m11c", E); open(os.path.join(HERE, "m11c.fk"), "w").write('# M11c: yellow packs and the taps for its robot frames (make_m11c.py)\nbox (20, -270) (470, 230)\nw = Literal<file="ents/m11c.ent"> @(0, 0)\n')
if __name__ == "__main__":
    others = [(read_layout(os.path.join(OUT, n + ".fkp")), (0, 0)) for n in ("m11b", "m11b_frame", "m11b_ports")]; keep = set().union(*(cells(l) for l, _ in others))
    d, lay = district("m11c", box=(145, -62, 230, 210), stands=Stands("h17.json", "h17s.json") if os.path.exists(os.path.join(HERE, "h17s.json")) else Stands("h17.json"), keep=keep, others=others, research="all", parts={"m11c": []}); print("on M11b's:", sorted(cells(read_layout(os.path.join(OUT, "m11c.fkp"))) & keep)[:9])
