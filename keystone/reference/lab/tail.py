"""The rest of the run from a save far along, with today's plan: the standing orders, what is left of Aquilo, and Ram.   tail.py SAVE aquilo|ram   writes run_SAVE.plan
aquilo: its works lie as ghosts or stand; from there on. ram: Aquilo stands, Ram's hull too; her goods, the studies, the voyage."""
import os, re, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); save, first = sys.argv[1:3]
L = open(os.path.join(HERE, "run.plan")).read().split("\n"); at = lambda s, k=0: next(i for i, l in enumerate(L) if i >= k and l.startswith(s))
beats = [re.sub(r" and built sv_\w+", "", l).replace("when time > 300m do", "when time > 1m do").replace("when done m7_sent do", "when time > 1m do") for l in L if l.startswith(("on r1_tour", "on north_nortour", "on m7_tails", "on m7_clean", "on albatross_study", "on aquilo_study2", "on ram_edge"))]
a, r = at("# ---- aquilo"), at("# ---- ram"); ends = at("on ", r); aq, ram = L[a:r], L[r:ends]; g = "../spine/out/"
again = [f"  game --file {g}aquilo{x}_floor.lua" for x in ("_west", "", "_lines")] + [f"  paste {g}aquilo{x}.fkp @0,0 ghosts on aquilo" for x in ("_west", "", "_lines")]
if first == "aquilo":
    i = next(k for k, l in enumerate(aq) if "aquilo_line1a: paste" in l); j = next(k for k, l in enumerate(aq) if "save aquilo" in l); q = next(k for k, l in enumerate(aq) if "aquilo_quant.fkp" in l)
    body = ["["] + again + ["  at +20m"] + again + ["  at +5m", f"  aquilo_works1a: paste {g}aquilo.fkp @0,0 ghosts on aquilo"] + aq[i:j + 1] + ["]", "[ at +1h"] + [l for k in range(6) for l in again + ["  at +30m"]][:-1] + ["]"] + aq[q - 1:q + 1] + ["]"] + ram
else:
    i = next(k for k, l in enumerate(ram) if "when research quantum-processor" in l)
    body = ["["] + ["  hull: game --file out/cargo_ram.lua hub=ram trip=own as=own"] + [l for l in ram[i:] if l.strip() not in ("(", ")")]
    d = 0
    for k, l in enumerate(body):      # the brackets of the stage's own frame fall away
        d += l.strip().startswith("[") - (l.strip() == "]")
        if d < 0: body = body[:k]; break
    body = [l.replace("built ram_hull", "done hull") for l in body]
open(os.path.join(HERE, f"run_{save}.plan"), "w").write("\n".join([f"# The rest of the run from {save} (written by lab/tail.py)", f"from {save}"] + body + beats + ["end +6000m", ""])); print(len(body), "lines")
