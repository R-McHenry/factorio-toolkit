"""Compile the Fulgora blocks: python3.12 keystone/bench/fulg_make.py KIND N  -> .game/mod/fulg-KIND-N.fkp
KIND: scrap (N segments side by side, each with its own scrap feed)."""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT)
from fk.api import *

def source(kind, n):
    if kind == "scrap":
        return 'import ScrapSeg from "../../keystone/blocks/fulg_scrap.fk"\n' + "".join(f"s{k} = ScrapSeg @({36 * k}, 0)\n" for k in range(n))
    if kind == "mine":
        return f'import ScrapMine from "../../keystone/blocks/fulg_mine.fk"\nm = ScrapMine<n={n}> @(0, 0)\n'
    if kind == "maker":
        return 'import PlantWorks from "../../keystone/blocks/fulg_maker.fk"\nm = PlantWorks @(0, 0)\n'
    if kind == "fuel":
        return 'import FuelWorks from "../../keystone/blocks/fulg_fuel.fk"\nm = FuelWorks @(0, 0)\n'
    if kind == "yard":
        return f'import Yard from "../../keystone/blocks/yard.fk"\nm = Yard<n={n}> @(0, 0)\n'
    if kind == "reserve":
        return 'import Reserve from "../../keystone/blocks/fulg_mine.fk"\nm = Reserve @(0, 0)\n'
    if kind == "split":
        return 'import Split from "../../keystone/blocks/fulg_mine.fk"\nm = Split @(0, 0)\n'
    if kind == "belts":
        return 'import BeltWorks from "../../keystone/blocks/fulg_belts.fk"\nm = BeltWorks @(0, 0)\n'
    if kind == "accu":
        return 'import AccuWorks from "../../keystone/blocks/fulg_accu.fk"\nm = AccuWorks @(0, 0)\n'
    if kind == "export":
        item, bar = {1: ("processing-unit", 10), 2: ("low-density-structure", 10), 3: ("electromagnetic-science-pack", 5)}[n]
        return f'import Export from "../../keystone/blocks/fulg_export.fk"\nm = Export<item={item}, bar={bar}> @(0, 0)\n'
    if kind == "rodpower":
        return 'import RodSeg from "../../keystone/blocks/fulg_power.fk"\ns = RodSeg @(0, 0)\n'
    if kind == "packs":
        rows = [("g", "iron-gear-wheel", 1.0), ("c", "copper-cable", 1.3), ("ic", "ice", 0.4), ("h", "holmium-ore", 0.55), ("s", "stone", 1.0),
                ("b", "battery", 1.4), ("gr", "electronic-circuit", 1.0), ("p", "plastic-bar", 0.2), ("o", "heavy-oil", 8.5)]
        ys = {"g": 0, "c": 2, "ic": 4, "h": 6, "s": 8, "b": 14, "gr": 16, "p": 24, "o": 33}
        x0 = 0
        out = 'import PackSeg from "../../keystone/blocks/fulg_packs.fk"\n'
        out += "".join(f"k{k} = PackSeg @({-44 * k}, 0)\n" for k in range(n))
        for key, item, rate in rows:
            out += f"port {key}: in {item} @(44, {ys[key]}, e) rate={rate * n}/s\n"
            out += f"net {key}in: {key} -> k0.{key}_i\n"
            out += "".join(f"net {key}{k}: k{k}.{key}_o -> k{k + 1}.{key}_i\n" for k in range(n - 1))
        out += "".join(f"net pkm{k}: k{k}.k_o -> k{k + 1}.k_i\n" for k in range(n - 1))
        out += f"port packs: out electromagnetic-science-pack @({-44 * (n - 1) - 1}, 39, w) rate={0.5 * n}/s\nnet po: k{n - 1}.k_o -> packs\n"
        return out
    raise SystemExit("kind?")

if __name__ == "__main__":
    kind, n = sys.argv[1], int(sys.argv[2])
    force(research="logistics")
    os.makedirs(os.path.join(ROOT, ".game", "mod"), exist_ok=True)
    src = os.path.join(ROOT, ".game", "mod", f"fulg-top-{kind}-{n}.fk")
    open(src, "w").write(source(kind, n))
    d = elaborate(src); t = asks(d)
    off = set()
    if kind == "packs":
        lo, hi = -44 * (n - 1), 44
        off = frozenset({(x, y) for x in range(lo - 8, hi + 9) for y in range(-8, 52) if not (lo <= x <= hi - 1 and 0 <= y <= 42) and (x, y) not in {(44, r) for r in (0, 2, 4, 6, 8, 14, 16, 24, 33)} | {(lo - 1, 39)}})
    if kind == "maker":
        inside = {(x, y) for x in range(0, 36) for y in range(0, 34)}
        off = frozenset((x, y) for x in range(-10, 48) for y in range(-10, 44) if (x, y) not in inside and x != 36)
    if kind == "accu":
        inside = {(x, y) for x in range(0, 18) for y in range(0, 10)}
        off = frozenset((x, y) for x in range(-10, 28) for y in range(-10, 20) if (x, y) not in inside)
    if kind == "fuel":
        inside = {(x, y) for x in range(0, 34) for y in range(0, 19)}
        off = frozenset((x, y) for x in range(-10, 44) for y in range(-10, 30) if (x, y) not in inside)
    opts = Options(keep_off=off, effort=Scoped(default=Effort(lanes=True, ground=True)))
    old = os.path.join(ROOT, ".game", "mod", f"fulg-{kind}-{n - 1}.fkp")
    if kind == "packs" and n > 1:
        start = standing_layout(d, old)
        p = plan_routes(d, start, t, options=opts)
        r = route(d, p.layout, t, options=opts, plan=p)
    else:
        r = route(d, standing_layout(d), t, options=opts)
    j = judge(d, r.layout, t, routed=r)
    for x in (*d.findings, *j.findings):
        if not x.warning: print("  ", "ERR", x.code, x.where, x.msg[:250])
    lay = r.layout
    if kind in ("packs", "maker", "fuel", "yard", "accu", "belts"):
        cover = place_poles(lay, pole="medium-electric-pole", keep_off=off)
        for f in cover.findings: print("   pole:", f.code, f.msg[:200])
        lay = merge(lay, cover.layout)
    if kind in ("maker", "fuel", "yard", "accu", "belts"):
        lay = place_wires(d, lay, keep_off=off).layout
    write_layout(lay, os.path.join(ROOT, ".game", "mod", f"fulg-{kind}-{n}.fkp"))
    if kind == "packs" and n > 1:
        new = set(open(os.path.join(ROOT, ".game", "mod", f"fulg-{kind}-{n}.fkp")).read().split("\n"))
        def what(text): return {tuple(l.split()[2:]) for l in text if l.startswith("e ")}
        was = what(open(old).read().split("\n"))
        print("   standing pieces gone or changed in the grown layout:", len(was - what(new)), "of", len(was), sorted(was - what(new))[:6])
    print(kind, n, "complete" if j.verdict.complete else j.verdict, len(lay.entities), "pieces")
    if kind == "packs" and n == 1:   # the segment as it is pasted again: without the stubs the top ports left outside its box
        keep = []
        for l in open(os.path.join(ROOT, ".game", "mod", f"fulg-{kind}-1.fkp")).read().split("\n"):
            if l.startswith("e "):
                x, y = map(int, l.split()[3].split(","))
                if not (0 <= x <= 43 and 0 <= y <= 42): continue
            keep.append(l)
        open(os.path.join(ROOT, ".game", "mod", "fulg-packs-seg.fkp"), "w").write("\n".join(keep))
    for f in check_power_budget(lay, ids=power_ids(d, lay)): print("   power:", f.code, f.msg[:200])
