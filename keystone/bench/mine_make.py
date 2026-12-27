"""Compile a mine alone or mines into a field smelter.
    python3.12 keystone/bench/mine_make.py strip N                  Mine<iron-ore, n=N>             -> .game/mod/mine-strip-N.fkp
    python3.12 keystone/bench/mine_make.py field A,B                strips stacked, alone             -> .game/mod/mine-field-A-B.fkp
    python3.12 keystone/bench/mine_make.py plates|steel A,B,C C     strips of A, B, C segments (stacked), coal mine of C, into
                                                                   Plates<n=8> or Steel<n=8>      -> .game/mod/mine-KIND.fkp
In the joint the smelter's origin is 0,0; the ore strips stand at -21-7n,20 and down, the coal mine at -16,20."""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT)
from fk.api import *
kind = sys.argv[1]
force(research="logistics")
os.makedirs(os.path.join(ROOT, ".game", "mod"), exist_ok=True)
src = os.path.join(ROOT, ".game", "mod", "mine-top.fk")
off = frozenset()
if kind == "strip":
    n = int(sys.argv[2]); name = f"mine-strip-{n}"
    top = f'import Mine from "../../keystone/blocks/mine.fk"\nm = Mine<n={n}> @(0, 0)\n'
elif kind == "field":
    strips = [int(x) for x in sys.argv[2].split(",")]; name = "mine-field-" + "-".join(map(str, strips))
    top = 'import Mine from "../../keystone/blocks/mine.fk"\n'
    for i, n in enumerate(strips): top += f'm{i} = Mine<n={n}> @(0, {7 * i})\n'
    for i in range(1, len(strips)): top += f'net j{i}: m{i}.out -> m{i-1}.more\n'
else:
    strips = [int(x) for x in sys.argv[2].split(",")]; c = int(sys.argv[3]); name = f"mine-{kind}"
    top = f'import Mine from "../../keystone/blocks/mine.fk"\nimport {kind.title()} from "../../keystone/blocks/smelter.fk"\n'
    top += f's = {kind.title()}<n=8> @(0, 0)\ncm = Mine<ore=coal, n={c}> @(-16, 20)\n'
    for i, n in enumerate(strips): top += f'm{i} = Mine<n={n}> @({-21 - 7 * max(strips)}, {20 + 7 * i})\n'
    for i in range(1, len(strips)): top += f'net j{i}: m{i}.out -> m{i-1}.more\n'
    top += "net ore: m0.out -> s.ore\nnet fuel: cm.out -> s.coal\n"
    # where the bench lays its drain for the plates, its power and two poles (smelter_feed.lua)
    out_row = 6 if kind == "plates" else 11
    off = frozenset((x, y) for x in range(-12, 0) for y in (5, 6, 7, out_row - 1, out_row, out_row + 1))
open(src, "w").write(top)
d = elaborate(src); t = asks(d)
r = route(d, standing_layout(d), t, options=Options(keep_off=off, effort=Scoped(default=Effort(lanes=True, ground=True, tier="fast-transport-belt"))))
j = judge(d, r.layout, t, routed=r)
for x in (*d.findings, *j.findings):
    print("  ", "warn" if x.warning else "ERR", x.code, x.where, x.msg[:300])
layout = r.layout
if kind in ("plates", "steel"):
    poles = [k for k, e in layout.entities.items() if e.name.endswith("electric-pole")]
    cover = place_poles(layout, pole="medium-electric-pole", standing=poles, keep_off=off)
    for x in cover.findings: print("   cover", x.code, x.msg[:300])
    layout = merge(layout, cover.layout)
    print("poles added", len(cover.layout.entities))
for x in check_power_budget(layout, ids=power_ids(d, layout)):
    print("  ", x.code, x.msg[:200])
write_layout(layout, os.path.join(ROOT, ".game", "mod", name + ".fkp"))
print(name, "complete" if j.verdict.complete else j.verdict, len(layout.entities), "pieces")
