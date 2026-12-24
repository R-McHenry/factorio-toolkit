"""The third iron: the near field (280,-60) is worked out by hour forty in the slow chain, sooner in the run, and its four ore lines feed home's smelters, M10's foundries and M11's purple. Twelve of Vulcanus's big drills on the open south of the mines' great field (8.8 million), a fast belt two hundred cells west, and a tree of splitters into the heads of the four old lines: thirty ore a second, and nothing downstream changes.
The ways were found by lab/way.py over what stood in the chain at hour 46 and what later stages lay down (ents/farore.json: the trunk, then the four branches)."""
import json, sys
from base import *
sys.path.insert(0, os.path.join(HERE, "lab"))
from way import pieces
main, *nets = json.load(open(os.path.join(HERE, "ents", "farore.json")))
def write(name, E, W=()): open(os.path.join(OUT, name + ".fkp"), "w").write(f"fkp 3 {name}\n" + "".join(f"e {l}\n" for l in E) + "".join(f"w 0 copper {w}\n" for w in W)); print(name, len(E))
if __name__ == "__main__":
    X = [525 + 6 * k for k in range(6)]; P = [517, 522] + [x + 3 for x in X[:-1]]
    write("farore_mine", [f"n{x} big-mining-drill {x},-60 S" for x in X] + [f"s{x} big-mining-drill {x},-54" for x in X] + [f"m{x} fast-transport-belt {x},-57 W" for x in range(557, 520, -1)] + [f"p{x} medium-electric-pole {x},{-57 if x == 517 else -58}" for x in P], [f"p{a} p{b}" for a, b in zip(P, P[1:])])
    tree = ["t1 fast-splitter 316,-52 W", "ta fast-transport-belt 315,-52 W", "tb fast-transport-belt 315,-51 W", "t2 fast-splitter 314,-53 W", "t3 fast-splitter 314,-51 W"]
    write("farore_way", pieces("m", main, "fast-") + tree + [q for t, p in zip("abcd", nets) for q in pieces(t, p)])
    from collections import Counter
    n = Counter()
    for f in ("farore_mine", "farore_way"): n.update(l.split()[2] for l in open(os.path.join(OUT, f + ".fkp")) if l.startswith("e "))
    print(dict(n))
