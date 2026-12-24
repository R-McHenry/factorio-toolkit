"""The planets' packs to the labs: the two belts' four lanes are taken (red, green, blue, white and military), so a requester chest south of the lower belt and a long hand over it for each of the nineteen labs, two roboports. Writes out/labs_more.fkp."""
from base import *
PACKS = ["metallurgic-science-pack", "electromagnetic-science-pack", "agricultural-science-pack", "production-science-pack", "utility-science-pack", "cryogenic-science-pack", "military-science-pack"]
FIL = "request_filters='{\"sections\":[{\"filters\":[" + ",".join('{"comparator":"=","count":%d,"index":%d,"name":"%s","quality":"normal"}' % (6, i + 1, p) for i, p in enumerate(PACKS)) + "],\"index\":1}]}'"
POLES = {(51, 157): 2, (58, 159): 2, (63, 159): 2, (69, 159): 2, (75, 159): 2, (78, 159): 2, (84, 159): 2, (92, 161): 3, (101, 161): 3, (109, 156): 3}
E = []
for i in range(19):
    x = 53 + 3 * i; c = [q for q in (x - 1, x + 1) if (q, 159) not in POLES and any(abs(q - px) <= r and abs(159 - py) <= r for (px, py), r in POLES.items())]
    assert c, x; E += [f"h{i} long-handed-inserter {c[0]},159 S", f"c{i} requester-chest {c[0]},161 {FIL}"]
E += ["pa roboport 62,165", "pb roboport 88,165", "q medium-electric-pole 65,162", "old small-electric-pole 63,159"]
if __name__ == "__main__":
    open(os.path.join(OUT, "labs_more.fkp"), "w").write("fkp 3 labs_more\n" + "".join(f"e {l}\n" for l in E) + "w 0 copper old q\n"); print(len(E), "pieces")
