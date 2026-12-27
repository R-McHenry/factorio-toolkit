"""The opening on paper: python3.12 keystone/opening/reckon.py [TRIALS]
Steps of five seconds: plates come from pits (burner drill dropping into a furnace) and rows (electric drill, belt, furnaces), benches
turn them into parts, parts become more of each. Tries many orders and prints the best as a table by minutes. Rough on purpose:
robots take LAG seconds from part to standing, a bench gets what the stock has, power is not counted."""
import random, sys
DT, LAG = 5, 45
R = {"gear": (.5, {"fe": 2}, 1), "cable": (.5, {"cu": 1}, 2), "circuit": (.5, {"fe": 1, "cable": 3}, 1), "belt": (.5, {"fe": 1, "gear": 1}, 2),
     "hand": (.5, {"fe": 1, "gear": 1, "circuit": 1}, 1), "furnace": (.5, {"stone": 5}, 1), "burner": (2, {"fe": 3, "gear": 3, "furnace": 1}, 1),
     "drill": (2, {"fe": 10, "gear": 5, "circuit": 3}, 1), "bench": (.5, {"fe": 9, "gear": 5, "circuit": 3}, 1), "lab": (2, {"gear": 10, "circuit": 10, "belt": 4}, 1),
     "red": (5, {"cu": 1, "gear": 1}, 1), "green": (6, {"belt": 1, "hand": 1}, 1)}
KIT = {"fe": 200, "cu": 200, "stone": 200, "belt": 200, "hand": 90, "burner": 10, "feore": 400, "cuore": 400}
# things that stand: parts, and what each gives a minute
THINGS = {"pit_fe": ({"burner": 1, "furnace": 1, "hand": 2, "belt": 4}, {"fe": 15}), "pit_cu": ({"burner": 1, "furnace": 1, "hand": 2, "belt": 4}, {"cu": 15}),
          "pit_stone": ({"burner": 1, "belt": 1}, {"stone": 15}), "pit_coal": ({"burner": 1, "belt": 2}, {"coal": 15}),
          "row_fe": ({"drill": 5, "furnace": 8, "hand": 16, "belt": 40}, {"fe": 150}), "row_cu": ({"drill": 5, "furnace": 8, "hand": 16, "belt": 40}, {"cu": 150}),
          "row_coal": ({"drill": 2, "belt": 30}, {"coal": 60}), "row_stone": ({"drill": 2, "belt": 20}, {"stone": 60})}
# studies in order: red, green packs, lab seconds a unit
STUDY = [("automation", 10, 0, 10), ("electric-mining-drill", 25, 0, 10), ("logistic-science-pack", 75, 0, 5), ("steel-processing", 50, 0, 5), ("logistics", 20, 0, 15)]
def play(plan, log=None):
    """plan: opening pits {thing: n}; benches {recipe: n} in order; order of the later things; share of science"""
    s = {k: 0.0 for k in list(R) + ["fe", "cu", "stone", "coal", "feore", "cuore"]}; s.update(KIT)
    stand = {k: 0 for k in THINGS}; coming = []; nb = {r: 0 for r in R}; labs = 0; t = 0; done = {}; reds = greens = 0; study = 0; prog = 0.0
    todo = [x for k, n in plan["pits"] for x in [k] * n] + plan["rows"]; benches = [x for r, n in plan["benches"] for x in [r] * n]
    marks = {}; made = {"fe": 0, "cu": 0}
    while t < 90 * 60:
        t += DT; m = DT / 60
        for x in [c for c in coming if c[0] <= t]:
            coming.remove(x); _, kind, what = x
            if kind == "thing": stand[what] += 1
            elif kind == "bench": nb[what] += 1
            else: labs += 1
        if t < 120: continue                     # the first orders are placed and flown
        burn = 3.6 * sum(stand[k] for k in stand if k.startswith("pit")) * m + .02 * m * 60 * 8 * (stand["row_fe"] + stand["row_cu"]) / 60 * 90
        coalrate = sum(stand[k] * THINGS[k][1].get("coal", 0) for k in stand) * m
        s["coal"] = s["coal"] + coalrate - burn; f = 1.0
        if s["coal"] < -200: f = max(.1, coalrate / max(burn, 1e-9)); s["coal"] = -200
        for k, n in stand.items():
            for i, q in THINGS[k][1].items():
                if i != "coal": s[i] += n * q * m * f; made[i] = made.get(i, 0) + n * q * m * f
        # the kit's ore goes through the first furnaces
        for o, p in (("feore", "fe"), ("cuore", "cu")):
            q = min(s[o], 4 * 18.75 * m) if stand["pit_fe"] else 0; s[o] -= q; s[p] += q
        # wants: the next few things to build
        want = {r: 0.0 for r in R}
        for k in todo[:3 if len(todo) and todo[0].startswith("pit") else 2]:
            for p, q in THINGS[k][0].items():
                if p in want: want[p] += q
        auto = study > 0
        if auto and benches: want["bench"] += min(3, len(benches))
        if labs < (1 if not auto else plan["labs"] if stand["row_fe"] > plan["sci_after"] or t > 1500 else 2): want["lab"] += 1
        sci = t > 240 and (study < 2 or stand["row_fe"] >= plan["sci_after"])
        if sci or study < len(STUDY): want["red"] += 20 if study < 2 else 60
        if study >= 3 and sci: want["green"] += 60
        for r in reversed(list(R)):              # a part's parts
            short = max(0, want[r] - s[r])
            for i, q in R[r][1].items():
                if i in want: want[i] += q * short / R[r][2]
        # benches work: one recipe each; the kit's three do what is most short, half their time lost to changing
        free = 3 * .5 * .5 * DT if t > 120 else 0
        for r in R:
            cap = nb[r] * .5 * DT; need = max(0, want[r] - s[r]) + (0 if nb[r] == 0 else 2)
            if need <= 0: continue
            crafts = min(cap + (free if nb[r] == 0 or cap == 0 else 0), need / R[r][2] * R[r][0]) / R[r][0]
            crafts = min([crafts] + [max(0, s[i]) / q for i, q in R[r][1].items()])
            if crafts <= 0: continue
            if nb[r] == 0: free -= crafts * R[r][0]
            for i, q in R[r][1].items(): s[i] -= crafts * q
            s[r] += crafts * R[r][2]
            if r == "red": reds += crafts
            if r == "green": greens += crafts
        # build
        i = 0
        while todo and i < 3:
            i += 1; k = todo[0]
            if k.startswith("row") and study < 2: break
            if all(s[p] >= q for p, q in THINGS[k][0].items()):
                for p, q in THINGS[k][0].items(): s[p] -= q
                coming.append((t + LAG, "thing", k)); todo.pop(0)
            else: break
        while auto and benches and s["bench"] >= 1: s["bench"] -= 1; coming.append((t + LAG, "bench", benches.pop(0)))
        if s["lab"] >= 1: s["lab"] -= 1; coming.append((t + LAG, "lab", None))
        # study
        if labs:
            if study < len(STUDY):
                name, r_, g_, sec = STUDY[study]; use = min(labs * DT / sec, s["red"], r_ - prog); s["red"] -= use; prog += use
                if prog >= r_ - 1e-6: done[name] = t / 60; study += 1; prog = 0
            else:
                use = min(labs * DT / 20, s["red"], s["green"]); s["red"] -= use; s["green"] -= use; done["green units"] = done.get("green units", 0) + use
        fe = sum(stand[k] * THINGS[k][1].get("fe", 0) for k in stand) * f; cu = sum(stand[k] * THINGS[k][1].get("cu", 0) for k in stand) * f
        if fe >= 740 and cu >= 340 and "full" not in marks: marks["full"] = t / 60
        if log and t % 300 == 0: log(f"{t // 60:4d} | {fe:4.0f} {cu:4.0f} | pits {sum(stand[k] for k in stand if k[:3] == 'pit'):3d} rows {sum(stand[k] for k in stand if k[:3] == 'row'):2d} benches {sum(nb.values()):3d} labs {labs:2d} | "
                                    f"stock fe {s['fe']:5.0f} cu {s['cu']:5.0f} stone {s['stone']:4.0f} coal {s['coal']:5.0f} | next {todo[0] if todo else '-':9s} | red {reds:5.0f} green {greens:5.0f}")
    return marks.get("full", 99), done.get("green units", 0), done
def some(rng):
    return {"pits": [("pit_coal", rng.randint(2, 6)), ("pit_fe", rng.randint(4, 24)), ("pit_cu", rng.randint(2, 6)), ("pit_stone", rng.randint(0, 4)), ("pit_fe", rng.randint(0, 16)), ("pit_coal", rng.randint(0, 4))],
            "benches": [("gear", rng.randint(1, 3)), ("cable", 1), ("circuit", rng.randint(1, 2)), ("drill", rng.randint(1, 2)), ("belt", 1), ("hand", rng.randint(1, 2)), ("furnace", 1), ("bench", 1),
                        ("gear", rng.randint(0, 3)), ("cable", 1), ("circuit", 1), ("red", rng.randint(4, 10)), ("green", rng.randint(6, 12))],
            "rows": rng.choice([["row_coal", "row_fe", "row_fe", "row_cu"], ["row_fe", "row_coal", "row_cu", "row_fe"], ["row_fe", "row_fe", "row_coal", "row_cu"]]) + ["row_stone", "row_fe", "row_fe", "row_coal", "row_cu", "row_fe"],
            "labs": rng.randint(6, 20), "sci_after": rng.randint(1, 4)}
if __name__ == "__main__":
    rng = random.Random(1); best = None
    for _ in range(int(sys.argv[1]) if len(sys.argv) > 1 else 300):
        p = some(rng); full, green, done = play(p); score = full - green / 60
        if best is None or score < best[0]: best = (score, p)
    now = {"pits": [("pit_coal", 2), ("pit_fe", 6), ("pit_cu", 2)], "benches": best[1]["benches"], "rows": best[1]["rows"], "labs": 8, "sci_after": 2}
    for name, p in (("as played: ten pits", now), ("best", best[1])):
        print(name, {k: v for k, v in p.items()}); r = play(p, print); print("  750/350 at minute", r[0], {k: round(v, 1) for k, v in r[2].items()})
