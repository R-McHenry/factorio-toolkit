"""gleba_bench.plan, fulgora_bench.plan: a planet's stage from the spider's landing on, on the kit's bare start with what the run knows by then (ents/known.txt); what the pad asks for lands by itself. python3.12 keystone/lab/landbench.py gleba|fulgora"""
import os, re, sys
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); W = sys.argv[1]
MARK, AT, NAME, KNOW, SAVES = {
    "gleba": ("yard1g: paste", (-102, -292), "spider-g", "", {"when built heat1g": "gl_yard", "when built works1g": "gl_clear", "when research biochamber": "gl_fields", "when built first1g": "gl_eggs", "when built cells1g": "gl_cells"}),
    "fulgora": ("yard1f: paste", (-12, -10), "spider-f", " foundry tungsten-carbide big-mining-drill tungsten-steel metallurgic-science-pack calcite-processing", {"when built yard1f": "fu_yard", "when built scrap1": "fu_scrap", "when built works1f": "fu_works"}),
    "aquilo": ("spider.lua go -18,-2", (-14, 4), "spider-a", " foundry tungsten-carbide big-mining-drill tungsten-steel metallurgic-science-pack calcite-processing holmium-processing recycling electromagnetic-plant electromagnetic-science-pack carbon-fiber agricultural-science-pack bioflux heating-tower speed-module speed-module-2 production-science-pack utility-science-pack rocket-turret planet-discovery-aquilo lithium-processing", {"when built west1a": "aq_west", "when built works1a and built line1a": "aq_works", "brine: paste": "aq_cells"})}[W]
t = open(f"{H}/{W}.plan").read().split("\n"); i = next(k for k, l in enumerate(t) if MARK in l); j = next(k for k, l in enumerate(t) if l.strip() == "save " + W)
trip = dict(re.findall(r'\["([\w-]+)"\] = (\d+)', next(l for l in open(f"{H}/out/cargo_{W}.lua") if l.strip().startswith('["1"]'))[8:])); trip["construction-robot"] = trip["logistic-robot"] = "0"
keep = [l for l in t[i:j] if not re.search(r"hub=swallow|hub=albatross|request @38|route\.lua", l)]
out = [f"# bench: {W} from the landing on (written by lab/landbench.py)", "from start", f"game --file lua/landing.lua on={W} atx={AT[0]} aty={AT[1]} ready construction-robot=50 logistic-robot=10 " + open(H + "/ents/known.txt").read().strip() + KNOW, "[ at +2s", f"  game --file spider.lua deploy surface={W} x={AT[0]} y={AT[1]} radius=6 label={NAME}", "  at +5s",
    f"  game --file lua/landing.lua on={W} trunk " + " ".join(f"{a}={n}" for a, n in trip.items() if n != "0") + " logistic-robot=10"]
for l in keep:
    out.append(l)
    for k, n in SAVES.items():
        if l.strip().startswith(k): out.append("  save " + n)
open(f"{H}/{W}_bench.plan", "w").write("\n".join(out + [f"  save {W[:2]}_end", "]", f"on fly repeat 1m when time > 0 do game --file lua/landing.lua on={W} fill", f"on look repeat 1m when time > 0 do game --file lua/landing.lua on={W} tell", "end +600m", ""]))
