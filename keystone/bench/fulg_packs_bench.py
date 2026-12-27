"""The pack segments on Fulgora, fed free from the east: fulg_packs_bench.py setup|one|grow|cut ITEM|full|stop (game .game/fulg).
Compile first: fulg_make.py packs 1. Segments are the one layout pasted again 44 to the west, and one pole wire."""
import os, sys
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "fulg_bench.py")).read().split("sys.path.insert(0, H)")[0])
X, Y = 944, 80
GOODS = [("iron-gear-wheel", 0), ("copper-cable", 2), ("ice", 4), ("holmium-ore", 6), ("stone", 8), ("battery", 14), ("electronic-circuit", 16), ("plastic-bar", 24)]
def paste(k): print(fk("paste", os.path.abspath(".game/mod/fulg-packs-seg.fkp"), f"@{X - 44 * k},{Y}", "on", "fulgora", "--sim", "--folder", B)[-300:])
def wire():
    o = lua("wire", f"{X},{Y}"); print(o)
def stat():
    d = {}
    for t in lua("stat", "empty").split():
        a, b = t.split("=", 1); d[a] = float(b)
    return d
def window(label, minutes, status=True):
    a = stat(); run(int(minutes * 60)); b = stat(); m = (b["tick"] - a["tick"]) / 3600
    def per(k): return (b.get(k, 0) - a.get(k, 0)) / m
    print(f"--- {label} ({m:.1f} min): packs delivered/min {b.get('got.electromagnetic-science-pack', 0) / m:.1f} | made "
          + " ".join(f"{n}={per('made.' + n):.0f}" for n in ("holmium-solution", "holmium-plate", "superconductor", "supercapacitor", "electrolyte", "accumulator", "electromagnetic-science-pack"))
          + " | used " + " ".join(f"{n}={per('used.' + n):.0f}" for n in ("holmium-ore", "battery", "stone", "iron-gear-wheel", "copper-cable", "ice", "electronic-circuit", "plastic-bar", "heavy-oil")), flush=True)
    if status: print("    " + " ".join(f"{n[3:]}x{int(v)}" for n, v in sorted(b.items()) if n.startswith("st.")), f"hurt={b.get('hurt')} ghosts={b.get('ghosts')}", flush=True)
step = sys.argv[1]
if step == "setup":
    paste(0)
    lua("feed", *[f"in:{n}@{X + 43},{Y + y}:E" for n, y in GOODS], f"pipe:heavy-oil@{X + 43},{Y + 33}", f"out:-@{X},{Y + 39}", f"power:{X + 60},{Y + 20}")
    print(lua("wire", f"{X},{Y}", f"{X + 63},{Y + 20}"))
elif step == "one": run(180); window("one segment", 5)
elif step == "grow":
    before = set(lua("mode", "stamp", f"{X},{Y},{X + 44},{Y + 40}").split("\n"))
    print(fk("game", f"for _,e in pairs(game.planets.fulgora.surface.find_entities_filtered{{area={{{{{X - 6},{Y + 38}}},{{{X},{Y + 43}}}}}}}) do e.destroy() end rcon.print('old drain gone')", "--sim", "--folder", B))
    paste(1)
    print(lua("feed", f"out:-@{X - 44},{Y + 39}"))
    print(lua("wire", f"{X + 1},{Y + 12}", f"{X - 2},{Y + 12}"))
    now = set(lua("mode", "stamp", f"{X},{Y},{X + 44},{Y + 40}").split("\n"))
    print(f"standing {len(before)} pieces, gone or changed {len(before - now)}")
    run(120); window("two segments", 5)
elif step == "window": window(sys.argv[2], float(sys.argv[3]))
elif step == "cut":
    item = sys.argv[2]; y = dict(GOODS)[item]
    lua("mode", "cutE", f"{X + 43},{Y + y}")
    window(f"{item} cut, first 5", 5, False); window(f"{item} cut, next 5", 5)
    lua("mode", "giveE", f"{X + 43},{Y + y}", item)
    window(f"{item} given back", 3)
elif step == "full":
    lua("mode", "shut", sys.argv[2]); run(120); window("output full", 2); lua("mode", "open", sys.argv[2]); run(60); window("drained", 3)
